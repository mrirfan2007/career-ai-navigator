"""
User model - OOP based schema definition
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    profileImage: Optional[str] = ""
    createdAt: Optional[datetime] = None


class UserDB:
    """Handles User document structure for MongoDB."""

    @staticmethod
    def new(name: str, email: str, hashed_password: str) -> dict:
        return {
            "name": name,
            "email": email.lower().strip(),
            "password": hashed_password,
            "role": "user",
            "profileImage": "",
            "suspended": False,
            "loginCount": 0,
            "lastLogin": None,
            "settings": {
                "ats": True,
                "skillGap": True,
                "emailNotify": True,
            },
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow(),
        }
