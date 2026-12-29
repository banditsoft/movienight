"""Database engine and session management."""
from collections.abc import Generator
from functools import lru_cache
from sqlalchemy import Engine
from sqlmodel import SQLModel, Session, create_engine

from app.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    url = settings.database_url
    connect_args: dict = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    else:
        connect_args["options"] = "-c timezone=UTC"
    return create_engine(
        url,
        connect_args=connect_args,
        pool_pre_ping=True,
    )


def get_session() -> Generator[Session, None, None]:
    with Session(get_engine()) as session:
        yield session


def init_db() -> None:
    """Create tables directly (used by tests; production uses Alembic)."""
    import app.models  # noqa: F401
    SQLModel.metadata.create_all(get_engine())
