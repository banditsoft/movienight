"""Script to create initial admin user."""
import secrets
from sqlmodel import Session, select
from db.config import get_database_url
from db.database import get_engine

# Create admin user
ADMIN_USERNAME = "admin"
ADMIN_EMAIL = "admin@fellowship.com"
ADMIN_PASSWORD = "admin123"  # Change this in production!


def create_admin():
    engine = get_engine()
    with Session(engine) as session:
        # Check if admin already exists
        existing = session.get("User", ADMIN_EMAIL)
        if existing:
            print(f"Admin user already exists: {ADMIN_EMAIL}")
            return
        
        # Create admin user
        from db.models import User
        admin_user = User(
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password_hash="admin_password_hash_placeholder",  # Replace with actual hash
            is_active=True,
        )
        
        session.add(admin_user)
        session.commit()
        
        print(f"Admin user created: {ADMIN_EMAIL}")
        print(f"To set a real password, update the admin record in the database")


if __name__ == "__main__":
    create_admin()
