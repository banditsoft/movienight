"""Database configuration using environment variables."""
import os


def get_database_url():
    """Get database connection URL from environment."""
    return os.getenv("DATABASE_URL", "postgresql://lotr:lotr@db:5432/lotr_db")

