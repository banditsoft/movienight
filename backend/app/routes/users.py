from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api", tags=["Users"])


# Simple user model for testing/demo purposes
class UserBase(BaseModel):
    username: str
    email: str


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    created_at: str

    class Config:
        from_attributes = True


# In-memory user storage for demo
users_db = {
    1: UserResponse(id=1, username="lotr_fan", email="fan@lotr.com", created_at="2024-01-01T00:00:00Z"),
}

user_counter = 2


@router.get("/users")
async def get_users():
    """Get all users."""
    return [{"id": uid, "username": user.username, "email": user.email, "created_at": user.created_at} for uid, user in users_db.items()]


@router.get("/users/{user_id}")
async def get_user(user_id: int):
    """Get a specific user by ID."""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_id, "username": users_db[user_id].username, "email": users_db[user_id].email, "created_at": users_db[user_id].created_at}


@router.post("/users", response_model=dict)
async def create_user(user: UserCreate):
    """Create a new user."""
    global user_counter
    new_user_data = {
        "id": user_counter,
        "username": user.username,
        "email": user.email,
        "created_at": "2024-12-29T12:00:00Z",
        "password": user.password  # In production, hash this!
    }
    users_db[user_counter] = new_user_data
    user_counter += 1
    return new_user_data


@router.put("/users/{user_id}")
async def update_user(user_id: int, user_data: dict):
    """Update a user."""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    existing = users_db[user_id]
    new_user_data = {
        "id": user_id,
        "username": user_data["username"],
        "email": user_data["email"],
        "created_at": existing.get("created_at", "")
    }
    users_db[user_id] = new_user_data
    return new_user_data


@router.delete("/users/{user_id}")
async def delete_user(user_id: int):
    """Delete a user."""
    if user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    del users_db[user_id]
    return {"message": f"User {user_id} deleted"}
