from pydantic import BaseModel, field_validator
from dao.users import UserDAO
from fastapi import HTTPException
import bcrypt

class UserCreate(BaseModel):
    username: str
    password: str

    @field_validator("username", "password")
    @classmethod
    def validate_string(cls, v):
        if not v or not v.strip():
            raise ValueError("Username or password cannot be empty.")
        return v

class UserHandler:
    def create_user(self, new_user: UserCreate):
        dao = UserDAO()

        existing_user = dao.get_user_by_username(new_user.username)
        if existing_user:
            raise HTTPException(status_code=400, detail="Username already exists")

        hashed_password = bcrypt.hashpw(new_user.password.encode("utf-8"), bcrypt.gensalt())
        
        return dao.create_user(new_user.username, hashed_password.decode("utf-8"))

    def get_user_by_username(self, username):
        dao = UserDAO()
        user = dao.get_user_by_username(username)

        if not user:
            raise HTTPException(status_code=400, detail="User not found")
        return user