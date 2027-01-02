"""End-to-end API tests covering Stages 1-5 core flows."""
from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import login_headers


def _create_member(client: TestClient, admin_headers: dict, email: str, display_name: str, password: str = "memberpass123") -> dict:
    inv = client.post("/api/invites", json={"display_name": display_name, "email": email}, headers=admin_headers)
    assert inv.status_code == 201, inv.text
    token = inv.json()["token"]

    check = client.get(f"/api/invites/validate/{token}")
    assert check.status_code == 200
    assert check.json()["valid"] is True
    assert check.json()["display_name"] == display_name

    reg = client.post(
        "/api/auth/register",
        json={"token": token, "display_name": display_name, "email": email, "password": password},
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
    local_inv = client.post("/api/invites", json={"display_name": "Matt", "email": "matt@home.local"}, headers=admin_headers)
    assert local_inv.status_code == 201, local_inv.text

    # Invite without email works and lets user supply both display_name and email at registration
    name_only_inv = client.post("/api/invites", json={"display_name": "Chris"}, headers=admin_headers)
    assert name_only_inv.status_code == 201, name_only_inv.text
    assert name_only_inv.json()["email"] is None
    assert name_only_inv.json()["display_name"] == "Chris"

    # Missing email at registration for an email-less invite fails validation
    no_email_reg = client.post(
        "/api/auth/register",
        json={"token": name_only_inv.json()["token"], "display_name": "Chris B", "password": "memberpass123"},
    )
    assert no_email_reg.status_code == 422

    chris_reg = client.post(
        "/api/auth/register",
        json={
            "token": name_only_inv.json()["token"],
            "display_name": "Chris B",
            "email": "chris@example.com",
            "password": "memberpass123",
        },
    )
    assert chris_reg.status_code == 201, chris_reg.text
    assert chris_reg.json()["user"]["display_name"] == "Chris B"
    assert chris_reg.json()["user"]["email"] == "chris@example.com"

    # User can override prefilled invite email during registration
    override_inv = client.post(
        "/api/invites",
        json={"display_name": "Dana", "email": "dana.old@example.com"},
        headers=admin_headers,
    )
    assert override_inv.status_code == 201, override_inv.text
    dana_reg = client.post(
        "/api/auth/register",
        json={
            "token": override_inv.json()["token"],
            "display_name": "Dana K",
            "email": "dana.new@example.com",
            "password": "memberpass123",
        },
    )
    assert dana_reg.status_code == 201, dana_reg.text
    assert dana_reg.json()["user"]["email"] == "dana.new@example.com"

    # Duplicate display names are allowed when creating invites
    dup_name_inv = client.post("/api/invites", json={"display_name": "Chris"}, headers=admin_headers)
    assert dup_name_inv.status_code == 201, dup_name_inv.text

    # Non-admin cannot create invites
    forbidden = client.post("/api/invites", json={"display_name": "X", "email": "x@example.com"}, headers=member["headers"])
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
    alex = login_headers(client, "admin@movienight.local", "newpassword123")

    # Changing email requires current_password
    no_pw = client.put("/api/profile", json={"email": "alex.new@movienight.local"}, headers=alex)
    assert no_pw.status_code == 400
    bad_pw = client.put(
        "/api/profile",
        json={"email": "alex.new@movienight.local", "current_password": "wrongpassword"},
        headers=alex,
    )
    assert bad_pw.status_code == 400

    # Changing email to another member's email returns 409
    _create_member(client, alex, "taken@example.com", "Taken")
    dup_email = client.put(
        "/api/profile",
        json={"email": "taken@example.com", "current_password": "newpassword123"},
        headers=alex,
    )
    assert dup_email.status_code == 409

    # Valid password updates email successfully
    ok_email = client.put(
        "/api/profile",
        json={"email": "Alex.New@movienight.local", "current_password": "newpassword123"},
        headers=alex,
    )
    assert ok_email.status_code == 200, ok_email.text
    assert ok_email.json()["email"] == "alex.new@movienight.local"
    login_headers(client, "alex.new@movienight.local", "newpassword123")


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


def test_notifications_and_push_status(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")

    # Invite & register a second member (Sam)
    inv = client.post("/api/invites", json={"display_name": "Sam", "email": "sam@example.com"}, headers=alex)
    assert inv.status_code == 201
    reg = client.post(
        "/api/auth/register",
        json={"token": inv.json()["token"], "display_name": "Sam", "password": "memberpass123"},
    )
    assert reg.status_code == 201
    sam = login_headers(client, "sam@example.com", "memberpass123")

    # Enable rating & review notifications for Alex
    upd = client.put(
        "/api/profile/settings",
        json={"notification_new_ratings": True, "notification_new_reviews": True},
        headers=alex,
    )
    assert upd.status_code == 200

    # Alex adds a movie -> Sam gets a new_movie notification (default True), Alex does not
    mv = client.post("/api/movies", json={"title": "Arrival", "release_year": 2016}, headers=alex)
    assert mv.status_code == 201
    movie_id = mv.json()["id"]

    sam_notifs = client.get("/api/notifications", headers=sam).json()
    assert sam_notifs["unread_count"] == 1
    assert sam_notifs["items"][0]["type"] == "new_movie"
    assert sam_notifs["items"][0]["link"] == f"/movies/{movie_id}?group=1"
    assert client.get("/api/notifications", headers=alex).json()["unread_count"] == 0

    # Sam rates before Alex -> Alex has NOT rated yet, so Alex gets NO rating notification
    assert client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 9}, headers=sam).status_code == 200
    assert client.get("/api/notifications", headers=alex).json()["unread_count"] == 0

    # Sam posts a review -> Alex gets a new_review notification
    assert client.post(f"/api/movies/{movie_id}/reviews", json={"review_text": "Brilliant sci-fi."}, headers=sam).status_code == 201
    alex_notifs = client.get("/api/notifications", headers=alex).json()
    assert alex_notifs["unread_count"] == 1
    assert alex_notifs["items"][0]["type"] == "new_review"

    # Alex rates the movie, then invite a 3rd member (Pat) who rates it -> Alex gets a blind-safe new_rating notification
    assert client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 8}, headers=alex).status_code == 200
    inv2 = client.post("/api/invites", json={"display_name": "Pat", "email": "pat@example.com"}, headers=alex)
    client.post(
        "/api/auth/register",
        json={"token": inv2.json()["token"], "display_name": "Pat", "password": "memberpass123"},
    )
    pat = login_headers(client, "pat@example.com", "memberpass123")
    assert client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 10}, headers=pat).status_code == 200

    alex_notifs = client.get("/api/notifications", headers=alex).json()
    rating_items = [n for n in alex_notifs["items"] if n["type"] == "new_rating"]
    assert len(rating_items) == 1
    assert "10" not in rating_items[0]["body"]  # Never leaks numeric score

    # Mark one read, mark all read, clear all
    first_id = alex_notifs["items"][0]["id"]
    assert client.post(f"/api/notifications/{first_id}/read", headers=alex).status_code == 200
    assert client.post("/api/notifications/read-all", headers=alex).status_code == 200
    assert client.get("/api/notifications", headers=alex).json()["unread_count"] == 0
    assert client.delete("/api/notifications", headers=alex).status_code == 204
    assert client.get("/api/notifications", headers=alex).json()["items"] == []

    # Web Push status endpoint responds cleanly (auto-generated keys when py_vapid is installed, else unconfigured)
    key_resp = client.get("/api/notifications/push/vapid-public-key", headers=alex)
    assert key_resp.status_code == 200
    status_resp = client.get("/api/notifications/push/status", headers=alex)
    assert status_resp.status_code == 200
    assert status_resp.json()["subscription_count"] == 0
    assert status_resp.json()["configured"] == key_resp.json()["configured"]
    if key_resp.json()["configured"]:
        assert key_resp.json()["public_key"]
        sub_resp = client.post(
            "/api/notifications/push/subscribe",
            json={"endpoint": "https://push.example/sub", "keys": {"p256dh": "abc", "auth": "def"}},
            headers=alex,
        )
        assert sub_resp.status_code == 201
        assert client.get("/api/notifications/push/status", headers=alex).json()["subscription_count"] == 1
        assert client.request(
            "DELETE",
            "/api/notifications/push/subscribe",
            json={"endpoint": "https://push.example/sub"},
            headers=alex,
        ).status_code == 204
    else:
        sub_resp = client.post(
            "/api/notifications/push/subscribe",
            json={"endpoint": "https://push.example/sub", "keys": {"p256dh": "abc", "auth": "def"}},
            headers=alex,
        )
        assert sub_resp.status_code == 503


def test_app_secrets_auto_generation_and_env_override(session, monkeypatch):
    from app.core.config import get_settings
    from app.services.secrets import get_or_create_secret_key, reset_secret_caches

    # Blank env -> generates strong key once and reuses it from DB
    monkeypatch.setenv("SECRET_KEY", "")
    get_settings.cache_clear()
    reset_secret_caches()
    first = get_or_create_secret_key(session)
    assert len(first) == 64
    reset_secret_caches()
    second = get_or_create_secret_key(session)
    assert second == first

    # Explicit env override wins without mutating DB
    monkeypatch.setenv("SECRET_KEY", "custom-explicit-override-secret-key")
    get_settings.cache_clear()
    reset_secret_caches()
    assert get_or_create_secret_key(session) == "custom-explicit-override-secret-key"

    # Restore test default
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-for-pytest-only")
    get_settings.cache_clear()
    reset_secret_caches()


def test_edit_movie_admin_only(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")

    # Invite and register a regular member
    invite = client.post("/api/invites", json={"display_name": "Sam", "email": "member@movienight.local"}, headers=alex).json()
    reg = client.post(
        "/api/auth/register",
        json={"token": invite["token"], "display_name": "Sam", "password": "memberpassword"},
    )
    assert reg.status_code == 201
    sam = login_headers(client, "member@movienight.local", "memberpassword")

    # Non-admin creates a movie
    created = client.post(
        "/api/movies",
        json={
            "title": "Original Title",
            "release_year": 2020,
            "runtime": 120,
            "overview": "Initial overview",
            "poster_url": "https://example.com/poster.jpg",
            "genres": ["Drama"],
        },
        headers=sam,
    )
    assert created.status_code == 201
    movie_id = created.json()["id"]

    # Non-admin cannot edit even a movie they added
    denied = client.put(
        f"/api/movies/{movie_id}",
        json={"title": "Hacked Title"},
        headers=sam,
    )
    assert denied.status_code == 403

    # Admin can edit and clear nullable fields
    updated = client.put(
        f"/api/movies/{movie_id}",
        json={
            "title": "Updated Title",
            "release_year": 2021,
            "runtime": None,
            "overview": "",
            "poster_url": None,
            "genres": ["Sci-Fi", "Thriller"],
        },
        headers=alex,
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["title"] == "Updated Title"
    assert body["release_year"] == 2021
    assert body["runtime"] is None
    assert body["overview"] is None
    assert body["poster_url"] is None
    assert body["genres"] == ["Sci-Fi", "Thriller"]


def test_admin_edit_member(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    sam_data = _create_member(client, alex, "sam@example.com", "Sam")
    sam_id = sam_data["user"]["id"]
    sam = sam_data["headers"]

    # Non-admin cannot edit member details
    denied = client.put(
        f"/api/members/{sam_id}",
        json={"display_name": "Nope"},
        headers=sam,
    )
    assert denied.status_code == 403

    # Duplicate email rejected with 409
    dup = client.put(
        f"/api/members/{sam_id}",
        json={"email": "admin@movienight.local"},
        headers=alex,
    )
    assert dup.status_code == 409

    # Admin updates display name and email
    updated = client.put(
        f"/api/members/{sam_id}",
        json={"display_name": "Samantha", "email": "samantha@example.com"},
        headers=alex,
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["display_name"] == "Samantha"
    assert body["email"] == "samantha@example.com"


def test_admin_delete_member(client: TestClient, admin_user: User):
    alex = login_headers(client, "admin@movienight.local", "adminpass123")
    temp_data = _create_member(client, alex, "temp@example.com", "Temp Tester")
    temp_id = temp_data["user"]["id"]
    temp = temp_data["headers"]

    # Non-admin cannot delete members; admin cannot delete self
    assert client.delete(f"/api/members/{admin_user.id}", headers=temp).status_code == 403
    assert client.delete(f"/api/members/{admin_user.id}", headers=alex).status_code == 400

    # Temp user creates a movie, watches it, rates it, reviews it, and skips it
    movie = client.post("/api/movies", json={"title": "Temp Movie", "release_year": 2024}, headers=temp)
    assert movie.status_code == 201
    movie_id = movie.json()["id"]

    assert client.post(f"/api/movies/{movie_id}/watch", json={"watched": True}, headers=temp).status_code == 200
    assert client.put(f"/api/movies/{movie_id}/ratings", json={"rating_value": 8}, headers=temp).status_code == 200
    assert client.post(f"/api/movies/{movie_id}/reviews", json={"review_text": "Test review"}, headers=temp).status_code == 201
    assert client.post(f"/api/movies/{movie_id}/skips", json={"reason": "Test skip"}, headers=temp).status_code == 200

    # Admin deletes the temp user
    deleted = client.delete(f"/api/members/{temp_id}", headers=alex)
    assert deleted.status_code == 204

    # User is gone from members list and cannot log in
    members = client.get("/api/members", headers=alex).json()
    assert all(m["id"] != temp_id for m in members)
    assert client.get(f"/api/members/{temp_id}", headers=alex).status_code == 404
    assert client.post("/api/auth/login", json={"email": "temp@example.com", "password": "memberpass123"}).status_code in (401, 403)

    # Movie still exists with "Deleted User" placeholder and none of the user's activity
    detail = client.get(f"/api/movies/{movie_id}", headers=alex).json()
    assert detail["added_by"]["display_name"] == "Deleted User"
    assert detail["added_by"]["id"] == 0
    assert detail["watched_by"] == []
    assert detail["rating_count"] == 0
    assert detail["review_count"] == 0
    assert detail["skip_count"] == 0
    assert client.get(f"/api/movies/{movie_id}/ratings", headers=alex).json()["ratings"] == []
    assert client.get(f"/api/movies/{movie_id}/reviews", headers=alex).json() == []
    assert client.get(f"/api/movies/{movie_id}/skips", headers=alex).json() == []

    # Invites created for the deleted user remain attributed to the admin who invited them
    invites = client.get("/api/invites", headers=alex).json()
    temp_invite = next((i for i in invites if i.get("email") == "temp@example.com"), None)
    assert temp_invite is not None
    assert temp_invite["invited_by"]["display_name"] == "Alex"

    # Search by "deleted user" finds the movie
    search = client.get("/api/movies?search=deleted%20user", headers=alex).json()
    assert any(m["id"] == movie_id for m in search["items"])


def test_rate_limiter_proxy_trust_and_bucket_pruning():
    from collections import deque
    from app.main import (
        _RATE_LIMIT_MAX_BUCKETS,
        _is_trusted_proxy_peer,
        _prune_rate_limit_buckets,
        _rate_limit_buckets,
    )

    assert _is_trusted_proxy_peer("127.0.0.1") is True
    assert _is_trusted_proxy_peer("172.18.0.2") is True
    assert _is_trusted_proxy_peer("10.0.0.5") is True
    assert _is_trusted_proxy_peer("::1") is True
    assert _is_trusted_proxy_peer("8.8.8.8") is False
    assert _is_trusted_proxy_peer("testclient") is False

    _rate_limit_buckets.clear()
    _rate_limit_buckets["1.1.1.1"] = deque([10.0])  # stale
    _rate_limit_buckets["2.2.2.2"] = deque([100.0])  # fresh
    _prune_rate_limit_buckets(cutoff=50.0)
    assert "1.1.1.1" not in _rate_limit_buckets
    assert "2.2.2.2" in _rate_limit_buckets

    # Active flood beyond max buckets evicts oldest entries
    _rate_limit_buckets.clear()
    for i in range(_RATE_LIMIT_MAX_BUCKETS + 5):
        _rate_limit_buckets[f"10.0.{i // 256}.{i % 256}"] = deque([100.0 + i])
    _prune_rate_limit_buckets(cutoff=50.0)
    assert len(_rate_limit_buckets) < _RATE_LIMIT_MAX_BUCKETS
    assert "10.0.0.0" not in _rate_limit_buckets
