"""Tests for DB-backed admin runtime settings and secret masking/backup exclusion."""
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.security import hash_password
from app.models import User, UserSettings
from app.services.backup import export_backup
from tests.conftest import login_headers


def _create_member(session: Session) -> User:
    user = User(
        email="member@movienight.local",
        display_name="Taylor",
        password_hash=hash_password("memberpass123"),
        avatar_color="#10b981",
        is_active=True,
        is_admin=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    session.add(UserSettings(user_id=user.id))  # type: ignore[arg-type]
    session.commit()
    return user


def test_admin_settings_requires_admin(client: TestClient, session: Session):
    _create_member(session)
    headers = login_headers(client, "member@movienight.local", "memberpass123")
    assert client.get("/api/admin/settings", headers=headers).status_code == 403
    assert client.put("/api/admin/settings", headers=headers, json={"sidebar_heading": "Hack"}).status_code == 403


def test_admin_branding_updates_public_config(client: TestClient, admin_user):
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    resp = client.put(
        "/api/admin/settings",
        headers=headers,
        json={
            "sidebar_heading": "Friday Flicks",
            "movie_list_heading": "Our Watchlist",
            "sidebar_logo_url": "https://example.com/logo.png",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["sidebar_heading"] == "Friday Flicks"
    assert data["movie_list_heading"] == "Our Watchlist"
    assert data["sidebar_logo_url"] == "https://example.com/logo.png"

    public_resp = client.get("/api/config")
    assert public_resp.status_code == 200
    assert public_resp.json() == {
        "sidebar_heading": "Friday Flicks",
        "movie_list_heading": "Our Watchlist",
        "sidebar_logo_url": "https://example.com/logo.png",
        "email_enabled": False,
    }


def test_admin_smtp_tmdb_vapid_and_backup_exclusion(client: TestClient, session: Session, admin_user):
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    resp = client.put(
        "/api/admin/settings",
        headers=headers,
        json={
            "smtp_host": "relay.local",
            "smtp_port": 2525,
            "smtp_username": "mailer",
            "smtp_password": "super-secret-smtp-password",
            "smtp_from_email": "movies@local.test",
            "smtp_from_name": "Friday Flicks",
            "smtp_use_tls": False,
            "smtp_use_ssl": False,
            "tmdb_api_key": "tmdb-secret-key-123",
            "vapid_subject": "mailto:admin@local.test",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["smtp_host"] == "relay.local"
    assert data["smtp_port"] == 2525
    assert data["smtp_password_set"] is True
    assert "smtp_password" not in data
    assert data["smtp_configured"] is True
    assert data["tmdb_api_key_set"] is True
    assert "tmdb_api_key" not in data
    assert data["tmdb_configured"] is True
    assert data["vapid_subject"] == "mailto:admin@local.test"

    # /api/admin/email/status reflects DB-saved SMTP settings
    status_resp = client.get("/api/admin/email/status", headers=headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["host"] == "relay.local"
    assert status_resp.json()["port"] == 2525

    # Test email uses DB-saved SMTP settings
    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server
    with patch("app.services.email.smtplib.SMTP", mock_smtp_cls):
        test_resp = client.post("/api/admin/email/test", headers=headers)
        assert test_resp.status_code == 200
    mock_smtp_cls.assert_called_once_with("relay.local", 2525, timeout=10)
    mock_server.login.assert_called_once_with("mailer", "super-secret-smtp-password")

    # Backup export excludes external secret keys
    backup = export_backup(session)
    secret_keys = {row["key"] for row in backup["tables"].get("app_secrets", [])}
    assert "smtp_password" not in secret_keys
    assert "tmdb_api_key" not in secret_keys

    # Clearing secrets works explicitly
    clear_resp = client.put(
        "/api/admin/settings",
        headers=headers,
        json={"clear_smtp_password": True, "clear_tmdb_api_key": True},
    )
    assert clear_resp.status_code == 200
    cleared = clear_resp.json()
    assert cleared["smtp_password_set"] is False
    assert cleared["tmdb_api_key_set"] is False
    assert cleared["tmdb_configured"] is False


def test_admin_session_expiry_and_logout_all(client: TestClient, session: Session, admin_user):
    _create_member(session)
    member_headers = login_headers(client, "member@movienight.local", "memberpass123")
    assert client.post("/api/admin/sessions/logout-all", headers=member_headers).status_code == 403

    admin_headers = login_headers(client, "admin@movienight.local", "adminpass123")
    defaults = client.get("/api/admin/settings", headers=admin_headers)
    assert defaults.status_code == 200
    assert defaults.json()["session_expire_days"] == 30

    # Valid update
    upd = client.put("/api/admin/settings", headers=admin_headers, json={"session_expire_days": 7})
    assert upd.status_code == 200
    assert upd.json()["session_expire_days"] == 7

    # Invalid value rejected
    bad = client.put("/api/admin/settings", headers=admin_headers, json={"session_expire_days": 999})
    assert bad.status_code == 422

    # Force logout invalidates tokens issued before tokens_valid_after
    with patch("app.services.runtime_settings.time.time", return_value=2000000000):
        revoke_resp = client.post("/api/admin/sessions/logout-all", headers=admin_headers)
        assert revoke_resp.status_code == 200
        assert revoke_resp.json()["ok"] is True

    assert client.get("/api/auth/me", headers=member_headers).status_code == 401
    assert client.get("/api/auth/me", headers=admin_headers).status_code == 401

