"""Tests for JSON database backup export, admin import, and first-run DR restore."""
import io
import json

from fastapi.testclient import TestClient

from app.models import User
from tests.conftest import login_headers


def _create_member(client: TestClient, admin_headers: dict, email: str, display_name: str) -> dict:
    inv = client.post("/api/invites", json={"display_name": display_name, "email": email}, headers=admin_headers)
    assert inv.status_code == 201, inv.text
    reg = client.post(
        "/api/auth/register",
        json={"token": inv.json()["token"], "display_name": display_name, "password": "memberpass123"},
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    return {
        "user": data["user"],
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
    }


def test_backup_export_requires_admin(client: TestClient, admin_user: User):
    assert client.get("/api/admin/backup/export").status_code == 401
    assert client.post(
        "/api/admin/backup/import",
        files={"file": ("backup.json", b"{}", "application/json")},
    ).status_code == 401

    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    member = _create_member(client, admin_headers, "member@example.com", "Member")

    assert client.get("/api/admin/backup/export", headers=member["headers"]).status_code == 403
    assert client.post(
        "/api/admin/backup/import",
        headers=member["headers"],
        files={"file": ("backup.json", b"{}", "application/json")},
    ).status_code == 403


def test_admin_backup_export_and_import_roundtrip(client: TestClient, admin_user: User):
    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")

    movie = client.post(
        "/api/movies",
        json={"title": "Arrival", "release_year": 2016, "genres": ["Sci-Fi"]},
        headers=admin_headers,
    )
    assert movie.status_code == 201, movie.text
    movie_id = movie.json()["id"]

    rating = client.put(
        f"/api/movies/{movie_id}/ratings",
        json={"rating_value": 9, "mark_watched": True},
        headers=admin_headers,
    )
    assert rating.status_code == 200, rating.text

    export_resp = client.get("/api/admin/backup/export", headers=admin_headers)
    assert export_resp.status_code == 200
    assert export_resp.headers["content-type"].startswith("application/json")
    assert "attachment;" in export_resp.headers["content-disposition"]

    backup_bytes = export_resp.content
    backup_data = json.loads(backup_bytes)
    assert backup_data["format"] == "movienight-backup"
    assert backup_data["schema_version"] == 2
    assert len(backup_data["tables"]["groups"]) == 1
    assert len(backup_data["tables"]["movies"]) == 1
    assert backup_data["tables"]["movies"][0]["title"] == "Arrival"
    assert "app_secrets" in backup_data["tables"]

    # Add another movie after the backup so we can verify restore replaces state.
    extra = client.post(
        "/api/movies",
        json={"title": "Temporary Movie", "release_year": 2025},
        headers=admin_headers,
    )
    assert extra.status_code == 201
    assert len(client.get("/api/movies", headers=admin_headers).json()["items"]) == 2

    # Invalid backup must fail and keep existing data untouched.
    bad_resp = client.post(
        "/api/admin/backup/import",
        headers=admin_headers,
        files={"file": ("bad.json", b'{"format": "wrong"}', "application/json")},
    )
    assert bad_resp.status_code == 400
    assert len(client.get("/api/movies", headers=admin_headers).json()["items"]) == 2

    # Restore valid backup and verify state is reverted to the snapshot.
    restore_resp = client.post(
        "/api/admin/backup/import",
        headers=admin_headers,
        files={"file": ("backup.json", io.BytesIO(backup_bytes), "application/json")},
    )
    assert restore_resp.status_code == 200, restore_resp.text
    assert restore_resp.json()["counts"]["movies"] == 1

    # Re-login and verify data matches snapshot.
    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    items = client.get("/api/movies", headers=admin_headers).json()["items"]
    assert [m["title"] for m in items] == ["Arrival"]


def test_first_run_setup_restore_and_lockout(client: TestClient):
    # Create a backup payload manually using an empty DB? First test invalid payload fails cleanly
    # and keeps setup unlocked.
    bad = client.post(
        "/api/auth/setup/restore",
        files={"file": ("bad.json", b"not json", "application/json")},
    )
    assert bad.status_code == 400
    assert client.get("/api/auth/bootstrap-status").json()["has_users"] is False

    # Setup first admin normally, export, then verify setup/restore is locked.
    setup = client.post(
        "/api/auth/setup",
        json={
            "email": "dr@movienight.local",
            "display_name": "DR Admin",
            "password": "drpassword123",
        },
    )
    assert setup.status_code == 201
    headers = {"Authorization": f"Bearer {setup.json()['access_token']}"}
    export_bytes = client.get("/api/admin/backup/export", headers=headers).content

    locked = client.post(
        "/api/auth/setup/restore",
        files={"file": ("backup.json", io.BytesIO(export_bytes), "application/json")},
    )
    assert locked.status_code == 403


def test_movies_export_import_requires_admin(client: TestClient, admin_user: User):
    assert client.get("/api/admin/backup/movies/export").status_code == 401
    assert client.post(
        "/api/admin/backup/movies/import",
        files={"file": ("movies.json", b"{}", "application/json")},
    ).status_code == 401

    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    member = _create_member(client, admin_headers, "member2@example.com", "Member Two")

    assert client.get("/api/admin/backup/movies/export", headers=member["headers"]).status_code == 403
    assert client.post(
        "/api/admin/backup/movies/import",
        headers=member["headers"],
        files={"file": ("movies.json", b"{}", "application/json")},
    ).status_code == 403


def test_movies_export_and_import_preserves_members_reviews_and_skips_duplicates(
    client: TestClient,
    admin_user: User,
):
    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    member = _create_member(client, admin_headers, "reviewer@example.com", "Reviewer")

    # Existing movie with a rating and review from member.
    m1 = client.post(
        "/api/movies",
        json={
            "title": "Dune",
            "release_year": 2021,
            "genres": ["Sci-Fi", "Adventure"],
            "overview": "Spice on Arrakis.",
            "tmdb_id": 438631,
            "imdb_id": "tt1160419",
        },
        headers=admin_headers,
    )
    assert m1.status_code == 201, m1.text
    m1_id = m1.json()["id"]

    rating = client.put(
        f"/api/movies/{m1_id}/ratings",
        json={"rating_value": 10, "mark_watched": True},
        headers=member["headers"],
    )
    assert rating.status_code == 200, rating.text

    review = client.post(
        f"/api/movies/{m1_id}/reviews",
        json={"review_text": "Stunning cinematography."},
        headers=member["headers"],
    )
    assert review.status_code == 201, review.text

    # Export movie list and verify it contains only portable movie fields.
    export_resp = client.get("/api/admin/backup/movies/export", headers=admin_headers)
    assert export_resp.status_code == 200
    assert export_resp.headers["content-type"].startswith("application/json")
    assert "attachment;" in export_resp.headers["content-disposition"]

    exported = json.loads(export_resp.content)
    assert exported["format"] == "movienight-movies"
    assert exported["schema_version"] == 1
    assert "tables" not in exported
    assert len(exported["movies"]) == 1
    assert exported["movies"][0]["title"] == "Dune"
    assert exported["movies"][0]["genres"] == ["Sci-Fi", "Adventure"]
    assert "added_by_user_id" not in exported["movies"][0]

    # Build an import payload containing:
    # - duplicate title with different casing/whitespace (skipped)
    # - duplicate tmdb_id with different title (skipped)
    # - two new movies, one duplicated inside the same file (only first imported)
    import_payload = {
        "format": "movienight-movies",
        "schema_version": 1,
        "movies": [
            {"title": "  dune  ", "release_year": 2021},
            {"title": "Dune: Part One (Alt)", "release_year": 2021, "tmdb_id": 438631},
            {"title": "Blade Runner 2049", "release_year": 2017, "genres": ["Sci-Fi"], "runtime": 164},
            {"title": "blade runner 2049", "release_year": 2017},
            {"title": "Arrival", "release_date": "2016-11-11", "imdb_id": "tt2543164"},
        ],
    }

    # Invalid format fails cleanly without touching DB.
    bad_resp = client.post(
        "/api/admin/backup/movies/import",
        headers=admin_headers,
        files={"file": ("bad.json", b'{"format": "movienight-backup"}', "application/json")},
    )
    assert bad_resp.status_code == 400
    assert client.get("/api/movies", headers=admin_headers).json()["total"] == 1

    # Valid import adds only non-duplicate movies.
    imp_resp = client.post(
        "/api/admin/backup/movies/import",
        headers=admin_headers,
        files={
            "file": (
                "movies.json",
                io.BytesIO(json.dumps(import_payload).encode("utf-8")),
                "application/json",
            )
        },
    )
    assert imp_resp.status_code == 200, imp_resp.text
    result = imp_resp.json()
    assert result["imported_count"] == 2
    assert result["skipped_count"] == 3
    assert result["total_in_file"] == 5
    assert result["skipped_titles"] == ["dune", "Dune: Part One (Alt)", "blade runner 2049"]

    # Verify movie list now has all 3 unique movies, and release_year was extracted from release_date.
    movies_list = client.get("/api/movies", headers=admin_headers).json()["items"]
    titles = {m["title"] for m in movies_list}
    assert titles == {"Dune", "Blade Runner 2049", "Arrival"}
    arrival = next(m for m in movies_list if m["title"] == "Arrival")
    assert arrival["release_year"] == 2016

    # Verify existing member, rating, and review are completely untouched.
    members = client.get("/api/members", headers=admin_headers).json()
    assert any(u["display_name"] == "Reviewer" for u in members)

    reviews = client.get(f"/api/movies/{m1_id}/reviews", headers=member["headers"]).json()
    assert len(reviews) == 1
    assert reviews[0]["review_text"] == "Stunning cinematography."

    ratings = client.get(f"/api/movies/{m1_id}/ratings", headers=member["headers"]).json()
    assert ratings["viewer_rating"] == 10
