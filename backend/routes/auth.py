"""
Auth routes - Login / Signup using Python argon2 + JWT
No Firebase, no JavaScript dependency
"""
import os
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, status, Response, Cookie
from jose import jwt, JWTError
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError
from database import get_db
from models.user import UserCreate, UserLogin, UserDB

router = APIRouter()

SECRET_KEY = os.getenv("SECRET_KEY", "career-ai-secret-change-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 24 * 7  # 7 days

_ph = PasswordHasher()


class AuthService:
    """OOP encapsulation of auth business logic."""

    @staticmethod
    def hash_password(password: str) -> str:
        return _ph.hash(password)

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        try:
            return _ph.verify(hashed, plain)
        except (VerifyMismatchError, VerificationError, Exception):
            return False

    @staticmethod
    def create_token(user_id: str, email: str, role: str) -> str:
        expire = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
        payload = {"sub": user_id, "email": email, "role": role, "exp": expire}
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

    @staticmethod
    def decode_token(token: str) -> dict:
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid or expired token")


auth_service = AuthService()


@router.post("/signup")
async def signup(data: UserCreate, response: Response):
    db = get_db()

    if len(data.name.strip()) < 2:
        raise HTTPException(status_code=400, detail="Name too short")
    if len(data.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    existing = await db["users"].find_one({"email": data.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = auth_service.hash_password(data.password)
    user_doc = UserDB.new(data.name, data.email, hashed)
    result = await db["users"].insert_one(user_doc)
    user_id = str(result.inserted_id)

    token = auth_service.create_token(user_id, data.email, "user")
    is_prod = os.getenv("RENDER") or os.getenv("RENDER_EXTERNAL_URL")
    response.set_cookie("token", token, httponly=True, samesite="lax",
                        max_age=60 * 60 * 24 * 7, secure=bool(is_prod))

    return {"msg": "Account created", "user": {"id": user_id, "name": data.name,
                                                "email": data.email, "role": "user"}, "token": token}


@router.post("/login")
async def login(data: UserLogin, response: Response):
    db = get_db()

    user = await db["users"].find_one({"email": data.email.lower()})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid email or password")
    if user.get("suspended"):
        raise HTTPException(status_code=403, detail="Account suspended")
    if not auth_service.verify_password(data.password, user["password"]):
        raise HTTPException(status_code=400, detail="Invalid email or password")

    user_id = str(user["_id"])
    token = auth_service.create_token(user_id, user["email"], user.get("role", "user"))

    await db["users"].update_one({"_id": user["_id"]},
                                 {"$set": {"lastLogin": datetime.utcnow()},
                                  "$inc": {"loginCount": 1}})

    is_prod = os.getenv("RENDER") or os.getenv("RENDER_EXTERNAL_URL")
    response.set_cookie("token", token, httponly=True, samesite="lax",
                        max_age=60 * 60 * 24 * 7, secure=bool(is_prod))

    return {"msg": "Login successful", "user": {"id": user_id, "name": user["name"],
                                                 "email": user["email"], "role": user.get("role", "user")},
            "token": token}


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("token")
    return {"msg": "Logged out"}
