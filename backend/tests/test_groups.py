"""Comprehensive tests for multi-group (multi-tenant) isolation, roles, invites, deletion, and migration."""
import io
import json
import os
import tempfile

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlmodel import Session

from app.core.config import get_settings
from app.models import User
from tests.conftest import login_headers


def _with_group(headers: dict, group_id: int) -> dict:
    return {**headers, "X-Group-Id": str(group_id)}


def _register_via_invite(
    client: TestClient,
    admin_headers: dict,
    group_id: int,
    display_name: str,
    email: str,
    password: str = "memberpass123",
) -> tuple[dict, dict]:
    inv = client.post(
        "/api/invites",
        json={"display_name": display_name, "email": email},
        headers=_with_group(admin_headers, group_id),
    )
    assert inv.status_code == 201, inv.text
    reg = client.post(
        "/api/auth/register",
        json={"token": inv.json()["token"], "display_name": display_name, "password": password},
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["joined_group_id"] == group_id
    return data["user"], {"Authorization": f"Bearer {data['access_token']}"}


def test_group_isolation_movies_tmdb_profiles_and_notifications(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")

    # Default group exists for admin
    groups = client.get("/api/groups", headers=alex).json()
    assert len(groups) == 1
    friends_id = groups[0]["id"]
    assert client.put(f"/api/groups/{friends_id}", json={"name": "Friends"}, headers=alex).status_code == 200

    # Create second group "Family"
    fam_resp = client.post(
        "/api/groups",
        json={"name": "Family", "movie_list_heading": "Family Watchlist"},
        headers=alex,
    )
    assert fam_resp.status_code == 201, fam_resp.text
    family_id = fam_resp.json()["id"]

    # Invite Sam only to Friends, Mom only to Family
    sam_user, sam = _register_via_invite(client, alex, friends_id, "Sam", "sam@example.com")
    mom_user, mom = _register_via_invite(client, alex, family_id, "Mom", "mom@example.com")

    # Sam cannot access Family group
    assert client.get("/api/movies", headers=_with_group(sam, family_id)).status_code == 403
    assert client.get("/api/members", headers=_with_group(sam, family_id)).status_code == 403

    # Same TMDB ID & IMDb ID can be added independently to both groups
    m_friends = client.post(
        "/api/movies",
        json={"title": "Dune", "release_year": 2021, "tmdb_id": 438631, "imdb_id": "tt1160419"},
        headers=_with_group(alex, friends_id),
    )
    assert m_friends.status_code == 201, m_friends.text
    m_friends_id = m_friends.json()["id"]

    m_family = client.post(
        "/api/movies",
        json={"title": "Dune", "release_year": 2021, "tmdb_id": 438631, "imdb_id": "tt1160419"},
        headers=_with_group(alex, family_id),
    )
    assert m_family.status_code == 201, m_family.text
    m_family_id = m_family.json()["id"]
    assert m_friends_id != m_family_id

    # Duplicate TMDB ID within the SAME group is still rejected
    dup = client.post(
        "/api/movies",
        json={"title": "Dune Dup", "tmdb_id": 438631},
        headers=_with_group(alex, friends_id),
    )
    assert dup.status_code == 409

    # Cross-group movie access returns 404
    assert client.get(f"/api/movies/{m_family_id}", headers=_with_group(alex, friends_id)).status_code == 404
    assert client.get(f"/api/movies/{m_family_id}/ratings", headers=_with_group(sam, friends_id)).status_code == 404

    # Ratings & reviews are isolated per group, and member profile stats stay scoped
    assert client.put(
        f"/api/movies/{m_family_id}/ratings",
        json={"rating_value": 10, "mark_watched": True},
        headers=_with_group(alex, family_id),
    ).status_code == 200
    assert client.post(
        f"/api/movies/{m_family_id}/reviews",
        json={"review_text": "Loved it with family!"},
        headers=_with_group(alex, family_id),
    ).status_code == 201

    # Viewing Alex's profile inside Friends must NOT leak Alex's Family rating/review/watch
    alex_profile_friends = client.get(
        f"/api/members/{admin_user.id}",
        headers=_with_group(sam, friends_id),
    )
    assert alex_profile_friends.status_code == 200
    prof_data = alex_profile_friends.json()
    assert prof_data["member"]["ratings_count"] == 0
    assert prof_data["member"]["reviews_count"] == 0
    assert prof_data["watched"] == []
    assert prof_data["ratings"] == []

    # Sam cannot view Mom's profile from Friends
    assert client.get(f"/api/members/{mom_user['id']}", headers=_with_group(sam, friends_id)).status_code == 404

    # Notifications: Sam only got the Friends movie notification (not Family), Mom only got Family
    sam_notifs = client.get("/api/notifications", headers=sam).json()["items"]
    assert len(sam_notifs) == 1
    assert sam_notifs[0]["group_id"] == friends_id
    assert sam_notifs[0]["group_name"] == "Friends"
    assert f"?group={friends_id}" in sam_notifs[0]["link"]
    assert "Friends" in sam_notifs[0]["title"]

    mom_notifs = client.get("/api/notifications", headers=mom).json()["items"]
    assert len(mom_notifs) == 1
    assert mom_notifs[0]["group_id"] == family_id
    assert mom_notifs[0]["group_name"] == "Family"
    assert f"?group={family_id}" in mom_notifs[0]["link"]


def test_group_admin_vs_server_admin_permissions(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    friends_id = client.get("/api/groups", headers=alex).json()[0]["id"]
    family_id = client.post("/api/groups", json={"name": "Family"}, headers=alex).json()["id"]

    sam_user, sam = _register_via_invite(client, alex, friends_id, "Sam", "sam@example.com")
    # Regular member cannot create groups, edit group settings, or invite
    assert client.post("/api/groups", json={"name": "Rogue"}, headers=sam).status_code == 403
    assert client.put(f"/api/groups/{friends_id}", json={"name": "Hacked"}, headers=sam).status_code == 403
    assert client.post(
        "/api/invites", json={"display_name": "Bob"}, headers=_with_group(sam, friends_id)
    ).status_code == 403

    # Promote Sam to Group Admin of Friends ONLY
    promote = client.put(
        f"/api/groups/{friends_id}/members/{sam_user['id']}/role",
        json={"is_admin": True},
        headers=alex,
    )
    assert promote.status_code == 200

    # Sam can now rename Friends, change picker settings, invite to Friends, and edit movies in Friends
    assert client.put(
        f"/api/groups/{friends_id}",
        json={"name": "Friday Friends", "picker_max_nominations": 3},
        headers=sam,
    ).status_code == 200
    assert client.put(
        "/api/picker/settings",
        json={"max_nominations": 2},
        headers=_with_group(sam, friends_id),
    ).status_code == 200
    inv = client.post(
        "/api/invites",
        json={"display_name": "Bob", "email": "bob@example.com"},
        headers=_with_group(sam, friends_id),
    )
    assert inv.status_code == 201
    bob_user, bob = _register_via_invite(client, sam, friends_id, "Bob2", "bob2@example.com")

    # Sam (Group Admin) can edit any movie in Friends
    m_bob = client.post("/api/movies", json={"title": "Matrix"}, headers=_with_group(bob, friends_id)).json()["id"]
    assert client.put(
        f"/api/movies/{m_bob}",
        json={"title": "The Matrix"},
        headers=_with_group(sam, friends_id),
    ).status_code == 200

    # Sam can remove Bob2 from Friends without deleting Bob2's account
    assert client.delete(f"/api/groups/{friends_id}/members/{bob_user['id']}", headers=sam).status_code == 204
    assert client.get("/api/groups", headers=bob).json() == []
    assert client.get("/api/auth/me", headers=bob).status_code == 200

    # Sam STILL cannot create/delete groups, touch Family, or access server admin endpoints
    assert client.post("/api/groups", json={"name": "Another"}, headers=sam).status_code == 403
    assert client.delete(f"/api/groups/{friends_id}", headers=sam).status_code == 403
    assert client.put(f"/api/groups/{family_id}", json={"name": "Nope"}, headers=sam).status_code == 403
    assert client.get("/api/admin/users", headers=sam).status_code == 403
    assert client.get("/api/admin/backup/export", headers=sam).status_code == 403

    # Sam (Group Admin) CAN export movies for Friends
    assert client.get("/api/admin/backup/movies/export", headers=_with_group(sam, friends_id)).status_code == 200


def test_existing_user_invite_accept_and_login_join(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    friends_id = client.get("/api/groups", headers=alex).json()[0]["id"]
    family_id = client.post("/api/groups", json={"name": "Family"}, headers=alex).json()["id"]
    work_id = client.post("/api/groups", json={"name": "Work"}, headers=alex).json()["id"]

    # Sam joins Friends first
    sam_user, sam = _register_via_invite(client, alex, friends_id, "Sam", "sam@example.com")

    # Inviting Sam's email to Friends again fails (already in Friends)
    dup_inv = client.post(
        "/api/invites",
        json={"display_name": "Sam", "email": "sam@example.com"},
        headers=_with_group(alex, friends_id),
    )
    assert dup_inv.status_code == 400

    # Inviting Sam's email to Family succeeds!
    fam_inv = client.post(
        "/api/invites",
        json={"display_name": "Sam", "email": "sam@example.com"},
        headers=_with_group(alex, family_id),
    )
    assert fam_inv.status_code == 201, fam_inv.text
    fam_token = fam_inv.json()["token"]

    # Validate returns group info
    val = client.get(f"/api/invites/validate/{fam_token}").json()
    assert val["valid"] is True
    assert val["group_id"] == family_id
    assert val["group_name"] == "Family"

    # Signed-in Sam accepts the Family invite with 1 click
    acc = client.post("/api/invites/accept", json={"token": fam_token}, headers=sam)
    assert acc.status_code == 200, acc.text
    assert acc.json()["group"]["id"] == family_id
    assert acc.json()["already_member"] is False
    assert {g["id"] for g in client.get("/api/groups", headers=sam).json()} == {friends_id, family_id}

    # Signed-out Sam can also log in with an invite_token for Work
    work_inv = client.post(
        "/api/invites",
        json={"display_name": "Sam", "email": "sam@example.com"},
        headers=_with_group(alex, work_id),
    )
    assert work_inv.status_code == 201
    login_resp = client.post(
        "/api/auth/login",
        json={
            "email": "sam@example.com",
            "password": "memberpass123",
            "invite_token": work_inv.json()["token"],
        },
    )
    assert login_resp.status_code == 200, login_resp.text
    assert login_resp.json()["joined_group_id"] == work_id
    assert {g["id"] for g in client.get("/api/groups", headers=sam).json()} == {friends_id, family_id, work_id}


def test_delete_group_preserves_users_and_supports_reset_last_group(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    group1_id = client.get("/api/groups", headers=alex).json()[0]["id"]
    sam_user, sam = _register_via_invite(client, alex, group1_id, "Sam", "sam@example.com")

    # Add movie, rating, invite in group 1
    m_id = client.post(
        "/api/movies",
        json={"title": "Inception", "release_year": 2010},
        headers=_with_group(alex, group1_id),
    ).json()["id"]
    client.put(
        f"/api/movies/{m_id}/ratings",
        json={"rating_value": 9, "mark_watched": True},
        headers=_with_group(sam, group1_id),
    )

    # Delete the ONLY group on the server (allowed for clear & recreate workflow)
    del_resp = client.delete(f"/api/groups/{group1_id}", headers=alex)
    assert del_resp.status_code == 204

    # Both users still exist and can authenticate, with 0 groups
    assert client.get("/api/groups", headers=alex).json() == []
    assert client.get("/api/groups", headers=sam).json() == []
    assert client.get("/api/movies", headers=sam).status_code == 409

    # Server Admin still sees Sam in /api/admin/users with empty groups list
    all_users = client.get("/api/admin/users", headers=alex).json()
    sam_entry = next(u for u in all_users if u["id"] == sam_user["id"])
    assert sam_entry["groups"] == []

    # Create a fresh group and re-add Sam directly
    fresh = client.post(
        "/api/groups",
        json={"name": "Fresh Club", "member_ids": [sam_user["id"]]},
        headers=alex,
    )
    assert fresh.status_code == 201, fresh.text
    fresh_id = fresh.json()["id"]

    assert [g["id"] for g in client.get("/api/groups", headers=sam).json()] == [fresh_id]
    assert client.get("/api/movies", headers=_with_group(sam, fresh_id)).json()["total"] == 0


def test_picker_is_isolated_between_groups(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    friends_id = client.get("/api/groups", headers=alex).json()[0]["id"]
    family_id = client.post("/api/groups", json={"name": "Family"}, headers=alex).json()["id"]

    _sam_u, sam = _register_via_invite(client, alex, friends_id, "Sam", "sam@example.com")
    client.post("/api/auth/heartbeat", headers=alex)
    client.post("/api/auth/heartbeat", headers=sam)

    # Friends has 2 online members -> can start poll
    friends_state = client.get("/api/picker/state", headers=_with_group(alex, friends_id)).json()
    assert friends_state["online_count"] == 2
    assert friends_state["can_start_poll"] is True

    # Family only has 1 online member (Alex) -> cannot start poll
    family_state = client.get("/api/picker/state", headers=_with_group(alex, family_id)).json()
    assert family_state["online_count"] == 1
    assert family_state["can_start_poll"] is False

    # Start poll in Friends; Family still has no active round
    assert client.post("/api/picker/start", headers=_with_group(alex, friends_id)).status_code == 201
    assert client.get("/api/picker/state", headers=_with_group(alex, family_id)).json()["active_round"] is None

    # Cannot nominate a Family movie inside Friends poll
    fam_movie_id = client.post(
        "/api/movies",
        json={"title": "Paddington"},
        headers=_with_group(alex, family_id),
    ).json()["id"]
    assert client.post(
        "/api/picker/nominate",
        json={"movie_id": fam_movie_id},
        headers=_with_group(alex, friends_id),
    ).status_code == 404


def test_v1_backup_restore_migrates_cleanly_into_default_group(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    v2_payload = client.get("/api/admin/backup/export", headers=alex).json()

    # Construct a legacy v1 backup payload (no groups / group_members / group_id columns)
    v1_tables = {
        k: v
        for k, v in v2_payload["tables"].items()
        if k not in ("groups", "group_members")
    }
    v1_tables["movies"] = [
        {
            "id": 1,
            "title": "Legacy Classic",
            "original_title": None,
            "release_year": 1999,
            "release_date": None,
            "overview": None,
            "poster_url": None,
            "backdrop_url": None,
            "genres": '["Sci-Fi"]',
            "runtime": 136,
            "tmdb_id": 603,
            "imdb_id": "tt0133093",
            "tmdb_rating": 8.2,
            "added_by_user_id": admin_user.id,
            "created_at": "2026-12-30T00:00:00Z",
            "updated_at": "2026-12-30T00:00:00Z",
        }
    ]
    v1_payload = {
        "format": "movienight-backup",
        "schema_version": 1,
        "exported_at": "2026-12-30T00:00:00Z",
        "tables": v1_tables,
    }

    resp = client.post(
        "/api/admin/backup/import",
        headers=alex,
        files={"file": ("v1.json", io.BytesIO(json.dumps(v1_payload).encode("utf-8")), "application/json")},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["counts"]["groups"] == 1
    assert resp.json()["counts"]["movies"] == 1

    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    movies = client.get("/api/movies", headers=alex).json()["items"]
    assert [m["title"] for m in movies] == ["Legacy Classic"]


def test_alembic_008_migration_backfills_existing_v7_database():
    """Upgrade a real Alembic v7 SQLite database with existing data to head (008_multi_group)."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_url = f"sqlite:///{db_path}"
    prev_db_url = os.environ.get("DATABASE_URL")
    try:
        os.environ["DATABASE_URL"] = db_url
        get_settings.cache_clear()
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        cfg = AlembicConfig(os.path.join(backend_dir, "alembic.ini"))
        cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
        cfg.set_main_option("sqlalchemy.url", db_url)

        # Upgrade to 007 first
        alembic_command.upgrade(cfg, "007_nullable_owner_fks")

        # Seed existing pre-multi-group data
        engine = create_engine(db_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO app_settings (key, value, updated_at) "
                    "VALUES ('branding.sidebar_heading', 'Cinema Club', '2026-12-30 00:00:00'), "
                    "('picker_max_nominations', '3', '2026-12-30 00:00:00')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO users (id, email, display_name, password_hash, avatar_color, is_active, is_admin, created_at, updated_at) "
                    "VALUES (1, 'a@b.com', 'Alex', 'hash', '#3b82f6', 1, 1, '2026-12-30 00:00:00', '2026-12-30 00:00:00'), "
                    "(2, 'c@d.com', 'Sam', 'hash', '#10b981', 1, 0, '2026-12-30 00:00:00', '2026-12-30 00:00:00')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO movies (id, title, tmdb_id, imdb_id, added_by_user_id, created_at, updated_at) "
                    "VALUES (10, 'Dune', 438631, 'tt1160419', 1, '2026-12-30 00:00:00', '2026-12-30 00:00:00')"
                )
            )
        engine.dispose()

        # Run 008 upgrade
        alembic_command.upgrade(cfg, "head")

        # Verify default group, memberships, backfilled movie, and composite uniqueness
        engine = create_engine(db_url)
        with engine.begin() as conn:
            grp = conn.execute(
                text("SELECT id, name, picker_max_nominations FROM groups")
            ).fetchone()
            assert grp is not None
            assert grp[1] == "Cinema Club"
            assert grp[2] == 3
            gid = grp[0]

            members = conn.execute(
                text("SELECT user_id, is_admin FROM group_members WHERE group_id = :g ORDER BY user_id"),
                {"g": gid},
            ).fetchall()
            assert members == [(1, 1), (2, 0)]

            movie_gid = conn.execute(text("SELECT group_id FROM movies WHERE id = 10")).scalar_one()
            assert movie_gid == gid

            # Verify a 2nd group can insert the SAME tmdb_id & imdb_id
            conn.execute(
                text(
                    "INSERT INTO groups (id, name, movie_list_heading, logo_url, picker_max_nominations, created_at, updated_at) "
                    "VALUES (99, 'Family', 'Family List', '', 1, '2026-12-30 00:00:00', '2026-12-30 00:00:00')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO movies (id, group_id, title, tmdb_id, imdb_id, added_by_user_id, created_at, updated_at) "
                    "VALUES (11, 99, 'Dune', 438631, 'tt1160419', 1, '2026-12-30 00:00:00', '2026-12-30 00:00:00')"
                )
            )
        engine.dispose()
    finally:
        if prev_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_url
        get_settings.cache_clear()
        if os.path.exists(db_path):
            os.unlink(db_path)


def test_group_logo_upload_validation_and_delete(client: TestClient, admin_user: User):
    from PIL import Image

    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    groups = client.get("/api/groups", headers=alex).json()
    gid = groups[0]["id"]

    # Regular member cannot upload or delete logo
    sam_user, sam = _register_via_invite(client, alex, gid, "Sam", "sam-logo@example.com")
    png_buf = io.BytesIO()
    Image.new("RGBA", (300, 150), (59, 130, 246, 200)).save(png_buf, format="PNG")
    png_bytes = png_buf.getvalue()

    assert (
        client.post(
            f"/api/groups/{gid}/logo",
            files={"file": ("logo.png", png_bytes, "image/png")},
            headers=sam,
        ).status_code
        == 403
    )

    # Admin uploads valid PNG -> resized and returned as data URI
    up = client.post(
        f"/api/groups/{gid}/logo",
        files={"file": ("logo.png", png_bytes, "image/png")},
        headers=alex,
    )
    assert up.status_code == 200, up.text
    logo_uri = up.json()["logo_url"]
    assert logo_uri.startswith("data:image/webp;base64,") or logo_uri.startswith("data:image/png;base64,")

    # SVG is rejected to prevent XSS
    svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    bad_svg = client.post(
        f"/api/groups/{gid}/logo",
        files={"file": ("logo.svg", svg_bytes, "image/svg+xml")},
        headers=alex,
    )
    assert bad_svg.status_code == 422

    # Oversized upload (> 2 MB) is rejected with 413
    too_big = client.post(
        f"/api/groups/{gid}/logo",
        files={"file": ("huge.png", b"x" * (2 * 1024 * 1024 + 10), "image/png")},
        headers=alex,
    )
    assert too_big.status_code == 413

    # Logo backing can be toggled between none, light, dark; invalid values rejected
    bg_light = client.put(f"/api/groups/{gid}", json={"logo_bg": "light"}, headers=alex)
    assert bg_light.status_code == 200, bg_light.text
    assert bg_light.json()["logo_bg"] == "light"

    bg_dark = client.put(f"/api/groups/{gid}", json={"logo_bg": "dark"}, headers=alex)
    assert bg_dark.status_code == 200, bg_dark.text
    assert bg_dark.json()["logo_bg"] == "dark"

    assert client.put(f"/api/groups/{gid}", json={"logo_bg": "neon"}, headers=alex).status_code == 422

    # Delete logo clears logo_url and resets logo_bg
    deleted = client.delete(f"/api/groups/{gid}/logo", headers=alex)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["logo_url"] == ""
    assert deleted.json()["logo_bg"] == "none"

