"""End-to-end API tests covering Stages 1-5 core flows."""
from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import login_headers


def _create_member(client: TestClient, admin_headers: dict, email: str, display_name: str, password: str = "memberpass123") -> dict:
    inv = client.post("/api/invites", json={"email": email}, headers=admin_headers)
    assert inv.status_code == 201, inv.text
    token = inv.json()["token"]

    check = client.get(f"/api/invites/validate/{token}")
    assert check.status_code == 200
    assert check.json()["valid"] is True

    reg = client.post(
        "/api/auth/register",
        json={"token": token, "display_name": display_name, "password": password},
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    return {
        "user": data["user"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
        "invite_token": token,
    }


def test_health_and_auth_guards(client: TestClient):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/movies").status_code == 401
    assert client.get("/api/members").status_code == 401
    assert client.get("/api/invites").status_code == 401


def test_first_run_setup_flow(client: TestClient):
    assert client.get("/api/auth/bootstrap-status").json()["has_users"] is False

    resp = client.post(
        "/api/auth/setup",
        json={
            "email": "owner@movienight.local",
            "display_name": "Alex",
            "password": "ownerpassword123",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["user"]["is_admin"] is True
    assert data["user"]["is_active"] is True
    assert data["access_token"]

    assert client.get("/api/auth/bootstrap-status").json()["has_users"] is True

    # Setup endpoint must be permanently locked once any user exists
    locked = client.post(
        "/api/auth/setup",
        json={
            "email": "attacker@evil.com",
            "display_name": "Attacker",
            "password": "badpassword123",
        },
    )
    assert locked.status_code == 403


def test_login_and_invite_only_registration(client: TestClient, admin_user: User):
    assert client.get("/api/auth/bootstrap-status").json()["has_users"] is True

    # Invalid password rejected
    bad = client.post("/api/auth/login", json={"email": "admin@movienight.local", "password": "wrong"})
    assert bad.status_code == 401

    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    me = client.get("/api/auth/me", headers=admin_headers)
    assert me.status_code == 200
    assert me.json()["is_admin"] is True

    # Invite & register member
    member = _create_member(client, admin_headers, "jess@example.com", "Jess")
    assert member["user"]["is_admin"] is False

    # Reusing invite token fails
    reused = client.get(f"/api/invites/validate/{member['invite_token']}")
    assert reused.json()["valid"] is False

    # Homelab .local emails are also accepted for invites
    local_inv = client.post("/api/invites", json={"email": "matt@home.local"}, headers=admin_headers)
    assert local_inv.status_code == 201, local_inv.text

    # Non-admin cannot create invites
    forbidden = client.post("/api/invites", json={"email": "x@example.com"}, headers=member["headers"])
    assert forbidden.status_code == 403


def test_independent_watch_status_and_filtering(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    jess = _create_member(client, alex, "jess@example.com", "Jess")["headers"]

    # Alex adds a movie
    m = client.post(
        "/api/movies",
        json={"title": "Dune: Part Two", "release_year": 2024, "genres": ["Sci-Fi"]},
        headers=alex,
    )
    assert m.status_code == 201, m.text
    movie_id = m.json()["id"]

    # Alex marks watched -> does NOT mark Jess watched
    tw = client.post(f"/api/movies/{movie_id}/watch", json={}, headers=alex)
    assert tw.status_code == 200
    assert tw.json()["watched"] is True
    assert [u["display_name"] for u in tw.json()["watched_by"]] == ["Alex"]

    alex_watched = client.get("/api/movies?status=watched", headers=alex).json()
    assert alex_watched["counts"] == {"all": 1, "watched": 1, "unwatched": 0}
    assert len(alex_watched["items"]) == 1

    jess_all = client.get("/api/movies?status=all", headers=jess).json()
    assert jess_all["counts"] == {"all": 1, "watched": 0, "unwatched": 1}
    assert jess_all["items"][0]["my_watched"] is False
    # Movie remains visible on Jess's list with Alex shown in watched_by
    assert [u["display_name"] for u in jess_all["items"][0]["watched_by"]] == ["Alex"]

    # Search by added_by display name
    by_alex = client.get("/api/movies?search=alex", headers=jess).json()
    assert len(by_alex["items"]) == 1
    by_jess = client.get("/api/movies?search=jess", headers=jess).json()
    assert len(by_jess["items"]) == 0


def test_blind_ratings_1_to_10_enforcement(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    jess = _create_member(client, alex, "jess@example.com", "Jess")["headers"]

    movie_id = client.post("/api/movies", json={"title": "Interstellar", "release_year": 2014}, headers=alex).json()["id"]

    # Range check
    bad = client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 11}, headers=alex)
    assert bad.status_code == 422

    # Alex rates 9/10
    r1 = client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 9}, headers=alex)
    assert r1.status_code == 200
    assert r1.json()["ratings_revealed"] is True
    assert r1.json()["average_rating"] == 9.0

    # Jess has NOT rated yet -> Alex's score MUST be hidden on both movie & member profile endpoints
    jess_view = client.get(f"/api/movies/{movie_id}/ratings", headers=jess).json()
    assert jess_view["ratings_revealed"] is False
    assert jess_view["average_rating"] is None
    assert jess_view["rating_count"] == 1
    assert jess_view["ratings"][0]["blind_locked"] is True
    assert jess_view["ratings"][0]["rating_value"] is None

    alex_profile_for_jess = client.get(f"/api/members/{admin_user.id}", headers=jess).json()
    assert alex_profile_for_jess["ratings"][0]["blind_locked"] is True
    assert alex_profile_for_jess["ratings"][0]["rating_value"] is None

    # Jess rates 7/10 -> both scores + 8.0 average reveal
    r2 = client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 7}, headers=jess).json()
    assert r2["ratings_revealed"] is True
    assert r2["average_rating"] == 8.0
    assert all(not e["blind_locked"] and e["rating_value"] is not None for e in r2["ratings"])


def test_reviews_limit_duplicates_and_skips(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    jess = _create_member(client, alex, "jess@example.com", "Jess")["headers"]
    movie_id = client.post("/api/movies", json={"title": "The Matrix", "release_year": 1999}, headers=alex).json()["id"]

    # Too long review rejected
    long_rv = client.post(f"/api/movies/{movie_id}/reviews", json={"review_text": "x" * 141}, headers=alex)
    assert long_rv.status_code == 422

    # Valid review created
    rv = client.post(f"/api/movies/{movie_id}/reviews", json={"review_text": "Timeless sci-fi classic."}, headers=alex)
    assert rv.status_code == 201
    rv_id = rv.json()["id"]

    # Duplicate rejected
    dup = client.post(f"/api/movies/{movie_id}/reviews", json={"review_text": "Second review"}, headers=alex)
    assert dup.status_code == 409

    # Another member cannot edit Alex's review
    assert client.put(f"/api/reviews/{rv_id}", json={"review_text": "Hacked"}, headers=jess).status_code == 403

    # Alex can update and delete
    upd = client.put(f"/api/reviews/{rv_id}", json={"review_text": "Still incredible!"}, headers=alex)
    assert upd.status_code == 200
    assert upd.json()["review_text"] == "Still incredible!"
    assert client.delete(f"/api/reviews/{rv_id}", headers=alex).status_code == 204

    # Skip log upsert & remove
    sk = client.post(f"/api/movies/{movie_id}/skips", json={"reason": "Seen it recently"}, headers=jess)
    assert sk.status_code == 200
    assert client.get(f"/api/movies/{movie_id}/skips", headers=alex).json()[0]["reason"] == "Seen it recently"
    assert client.delete(f"/api/movies/{movie_id}/skips", headers=jess).status_code == 204


def test_tmdb_unconfigured_fallback(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    resp = client.get("/api/movies/tmdb/search?query=Dune", headers=alex)
    assert resp.status_code == 200
    assert resp.json()["configured"] is False
    assert resp.json()["results"] == []


def test_profile_and_settings_update(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    prof = client.put("/api/profile", json={"display_name": "Alex J", "avatar_color": "#22c55e"}, headers=alex)
    assert prof.status_code == 200
    assert prof.json()["display_name"] == "Alex J"

    prefs = client.put(
        "/api/profile/settings",
        json={"notification_new_movies": False, "notification_new_reviews": True},
        headers=alex,
    )
    assert prefs.status_code == 200
    assert prefs.json()["notification_new_movies"] is False
    assert prefs.json()["notification_new_reviews"] is True

    pw = client.put(
        "/api/profile/password",
        json={"current_password": "adminpass123", "new_password": "newpassword123"},
        headers=alex,
    )
    assert pw.status_code == 200
    login_headers(client, "admin@movienight.local", "newpassword123")


def test_admin_enable_disable_and_password_reset(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    jess_data = _create_member(client, alex, "jess@example.com", "Jess")
    jess_id = jess_data["user"]["id"]
    jess_headers = jess_data["headers"]

    # Non-admin cannot disable or generate reset links
    assert client.put(f"/api/members/{admin_user.id}/status", json={"is_active": False}, headers=jess_headers).status_code == 403
    assert client.post(f"/api/members/{admin_user.id}/reset-password", headers=jess_headers).status_code == 403

    # Admin cannot disable self
    assert client.put(f"/api/members/{admin_user.id}/status", json={"is_active": False}, headers=alex).status_code == 400

    # Admin disables Jess -> Jess loses access and cannot log in
    dis = client.put(f"/api/members/{jess_id}/status", json={"is_active": False}, headers=alex)
    assert dis.status_code == 200
    assert dis.json()["is_active"] is False

    assert client.get("/api/movies", headers=jess_headers).status_code == 403
    assert client.post("/api/auth/login", json={"email": "jess@example.com", "password": "memberpass123"}).status_code == 403

    # Admin still sees disabled member in /api/members and can view profile
    members_for_admin = client.get("/api/members", headers=alex).json()
    jess_entry = next((m for m in members_for_admin if m["id"] == jess_id), None)
    assert jess_entry is not None
    assert jess_entry["is_active"] is False
    assert client.get(f"/api/members/{jess_id}", headers=alex).status_code == 200

    # Admin re-enables Jess -> Jess can sign in again
    enb = client.put(f"/api/members/{jess_id}/status", json={"is_active": True}, headers=alex)
    assert enb.status_code == 200
    assert enb.json()["is_active"] is True
    login_headers(client, "jess@example.com", "memberpass123")

    # Admin generates reset link -> generating a second invalidates the first
    rst1 = client.post(f"/api/members/{jess_id}/reset-password", headers=alex)
    assert rst1.status_code == 200, rst1.text
    old_token = rst1.json()["token"]

    rst2 = client.post(f"/api/members/{jess_id}/reset-password", headers=alex)
    assert rst2.status_code == 200, rst2.text
    new_token = rst2.json()["token"]
    assert "/reset-password?token=" in rst2.json()["reset_url"]

    assert client.get(f"/api/auth/reset-password/validate/{old_token}").json()["valid"] is False
    val = client.get(f"/api/auth/reset-password/validate/{new_token}")
    assert val.status_code == 200
    assert val.json()["valid"] is True
    assert val.json()["display_name"] == "Jess"

    # Jess completes reset -> old password fails, new password works, token cannot be reused
    done = client.post(
        "/api/auth/reset-password",
        json={"token": new_token, "new_password": "tempPassword99"},
    )
    assert done.status_code == 200, done.text
    assert done.json()["access_token"]
    assert client.get(f"/api/auth/reset-password/validate/{new_token}").json()["valid"] is False
    assert client.post("/api/auth/login", json={"email": "jess@example.com", "password": "memberpass123"}).status_code == 401
    jess_new_headers = login_headers(client, "jess@example.com", "tempPassword99")

    # Promote / demote admin role
    assert client.put(f"/api/members/{admin_user.id}/role", json={"is_admin": False}, headers=jess_new_headers).status_code == 403
    assert client.put(f"/api/members/{admin_user.id}/role", json={"is_admin": False}, headers=alex).status_code == 400

    prom = client.put(f"/api/members/{jess_id}/role", json={"is_admin": True}, headers=alex)
    assert prom.status_code == 200
    assert prom.json()["is_admin"] is True
    assert client.get("/api/invites", headers=jess_new_headers).status_code == 200

    dem = client.put(f"/api/members/{jess_id}/role", json={"is_admin": False}, headers=alex)
    assert dem.status_code == 200
    assert dem.json()["is_admin"] is False
    assert client.get("/api/invites", headers=jess_new_headers).status_code == 403
