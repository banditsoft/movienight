"""Tests for optional SMTP relay email delivery configured via Admin Settings."""
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.core.security import hash_password
from app.models import User, UserSettings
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


def _configure_smtp(client: TestClient, headers: dict, **overrides) -> None:
    payload = {
        "smtp_host": "mail.local",
        "smtp_port": 25,
        "smtp_username": "",
        "clear_smtp_password": True,
        "smtp_from_email": "movienight@local.test",
        "smtp_from_name": "Movie Night Test",
        "smtp_use_tls": False,
        "smtp_use_ssl": False,
    }
    payload.update(overrides)
    if payload.get("smtp_password"):
        payload.pop("clear_smtp_password", None)
    resp = client.put("/api/admin/settings", headers=headers, json=payload)
    assert resp.status_code == 200, resp.text


def test_email_status_and_test_when_unconfigured(client: TestClient, admin_user):
    headers = login_headers(client, "admin@movienight.local", "adminpass123")

    status_resp = client.get("/api/admin/email/status", headers=headers)
    assert status_resp.status_code == 200
    assert status_resp.json()["configured"] is False

    test_resp = client.post("/api/admin/email/test", headers=headers)
    assert test_resp.status_code == 400

    invite_resp = client.post(
        "/api/invites",
        headers=headers,
        json={"display_name": "Sam", "email": "sam@example.com"},
    )
    assert invite_resp.status_code == 201
    assert invite_resp.json()["email_sent"] is False


def test_admin_email_endpoints_require_admin(client: TestClient, session: Session):
    _create_member(session)
    headers = login_headers(client, "member@movienight.local", "memberpass123")
    assert client.get("/api/admin/email/status", headers=headers).status_code == 403
    assert client.post("/api/admin/email/test", headers=headers).status_code == 403


def test_local_relay_plain_smtp_test_and_invite(client: TestClient, admin_user):
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    _configure_smtp(client, headers)

    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    with patch("app.services.email.smtplib.SMTP", mock_smtp_cls):
        status_resp = client.get("/api/admin/email/status", headers=headers)
        assert status_resp.status_code == 200
        data = status_resp.json()
        assert data["configured"] is True
        assert data["host"] == "mail.local"
        assert data["port"] == 25
        assert data["use_tls"] is False
        assert data["use_ssl"] is False

        test_resp = client.post("/api/admin/email/test", headers=headers)
        assert test_resp.status_code == 200
        assert test_resp.json()["sent_to"] == "admin@movienight.local"

        invite_resp = client.post(
            "/api/invites",
            headers=headers,
            json={"display_name": "Jamie", "email": "jamie@example.com"},
        )
        assert invite_resp.status_code == 201
        assert invite_resp.json()["email_sent"] is True

    assert mock_server.send_message.call_count == 2
    mock_server.starttls.assert_not_called()
    mock_server.login.assert_not_called()


def test_starttls_and_auth_on_password_reset(client: TestClient, session: Session, admin_user):
    member_user = _create_member(session)
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    _configure_smtp(
        client,
        headers,
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_username="user",
        smtp_password="secret",
        smtp_use_tls=True,
        smtp_use_ssl=False,
    )
    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    with patch("app.services.email.smtplib.SMTP", mock_smtp_cls):
        resp = client.post(f"/api/members/{member_user.id}/reset-password", headers=headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["email_sent"] is True
        assert "/reset-password?token=" in body["reset_url"]

    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("user", "secret")
    mock_server.send_message.assert_called_once()


def test_smtp_ssl_and_graceful_invite_failure(client: TestClient, admin_user):
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    _configure_smtp(
        client,
        headers,
        smtp_host="smtp.example.com",
        smtp_port=465,
        smtp_username="user",
        smtp_password="secret",
        smtp_use_tls=False,
        smtp_use_ssl=True,
    )

    mock_ssl_cls = MagicMock()
    mock_ssl_cls.side_effect = OSError("Connection refused")

    with patch("app.services.email.smtplib.SMTP_SSL", mock_ssl_cls):
        # Invite still succeeds even when SMTP relay is unreachable
        invite_resp = client.post(
            "/api/invites",
            headers=headers,
            json={"display_name": "Morgan", "email": "morgan@example.com"},
        )
        assert invite_resp.status_code == 201
        assert invite_resp.json()["email_sent"] is False
        assert "/register?token=" in invite_resp.json()["invite_url"]

        # Admin test endpoint surfaces the relay error cleanly
        test_resp = client.post("/api/admin/email/test", headers=headers)
        assert test_resp.status_code == 502
        assert "Connection refused" in test_resp.json()["detail"]


def test_forgot_password_flow_and_public_config_flag(client: TestClient, session: Session, admin_user):
    member_user = _create_member(session)

    # Disabled by default when SMTP is unconfigured
    cfg_off = client.get("/api/config")
    assert cfg_off.status_code == 200
    assert cfg_off.json()["email_enabled"] is False
    assert client.post("/api/auth/forgot-password", json={"email": member_user.email}).status_code == 400

    # Enable SMTP via Admin Settings
    headers = login_headers(client, "admin@movienight.local", "adminpass123")
    _configure_smtp(client, headers)

    cfg_on = client.get("/api/config")
    assert cfg_on.status_code == 200
    assert cfg_on.json()["email_enabled"] is True

    mock_server = MagicMock()
    mock_smtp_cls = MagicMock()
    mock_smtp_cls.return_value.__enter__.return_value = mock_server

    with patch("app.services.email.smtplib.SMTP", mock_smtp_cls):
        unknown_resp = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
        known_resp = client.post("/api/auth/forgot-password", json={"email": member_user.email})

    assert unknown_resp.status_code == 200
    assert known_resp.status_code == 200
    # Identical generic message prevents email enumeration
    assert unknown_resp.json()["message"] == known_resp.json()["message"]
    # Email is only sent for the real active account
    assert mock_server.send_message.call_count == 1

