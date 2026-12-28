"""Database session management."""
from sqlmodel import SQLModel, create_engine, Session
from typing import Generator
from .config import get_database_url


def get_engine() -> engine:
    """Get database engine with connection pooling."""
    return create_engine(
        get_database_url(),
        connect_args={
            "options": "-c timezone=UTC"
        },
        pool_pre_ping=True,  # Handle connection issues gracefully
    )


def get_session() -> Generator[Session, None, None]:
    """Get database session (context manager)."""
    engine = get_engine()
    
    with Session(engine) as session:
        yield session


# Create tables when the database module is imported (for development)
# In production, this should be done via migrations or startup event
def init_db_tables():
    """Create all database tables."""
    SQLModel.metadata.create_all(get_engine())
