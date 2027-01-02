"""Pytest fixtures using an isolated SQLite database per test."""
import os
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel, Session, create_engine

# Set safe test defaults before importing app modules
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only")

from app.core.database import get_session
from app.core.security import hash_password
from app.main import _rate_limit_buckets, _rate_limit_lock, app
from app.models import Group, GroupMember, User, UserSettings
from app.services.runtime_settings import reset_runtime_settings_cache


@pytest.fixture(autouse=True)
def reset_rate_limiter() -> Generator[None, None, None]:
    """Keep tests isolated from the in-memory auth rate limiter and runtime settings cache."""
    reset_runtime_settings_cache()
    with _rate_limit_lock:
        _rate_limit_buckets.clear()
    yield
    reset_runtime_settings_cache()
    with _rate_limit_lock:
        _rate_limit_buckets.clear()


@pytest.fixture()
def session() -> Generator[Session, None, None]:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        yield s
    engine.dispose()
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture()
def client(session: Session) -> Generator[TestClient, None, None]:
    def _override():
        yield session

    app.dependency_overrides[get_session] = _override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_user(session: Session) -> User:
    user = User(
        email="admin@movienight.local",
        display_name="Alex",
        password_hash=hash_password("adminpass123"),
        avatar_color="#7c3aed",
        is_active=True,
        is_admin=True,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    session.add(UserSettings(user_id=user.id))  # type: ignore[arg-type]
    group = Group(
        name="Movie Night",
        movie_list_heading="Shared Movie List",
        logo_url="",
        picker_max_nominations=1,
        created_by_user_id=user.id,
    )
    session.add(group)
    session.flush()
    session.add(
        GroupMember(
            group_id=group.id,  # type: ignore[arg-type]
            user_id=user.id,  # type: ignore[arg-type]
            is_admin=True,
        )
    )
    session.commit()
    return user


def login_headers(client: TestClient, email: str, password: str) -> dict:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
