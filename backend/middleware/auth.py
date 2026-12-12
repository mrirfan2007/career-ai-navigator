"""
JWT token verification middleware - pure Python, no Firebase
"""
import os
from fastapi import Header, HTTPException, status, Cookie
from jose import jwt, JWTError
from bson import ObjectId
from database import get_db

SECRET_KEY = os.getenv("SECRET_KEY", "career-ai-secret-change-in-production")
ALGORITHM = "HS256"


class TokenVerifier:
    """OOP-based auth dependency."""

    def __init__(self, require_admin: bool = False):
        self.require_admin = require_admin

    async def __call__(self, authorization: str = Header(default=None),
                       token: str = Cookie(default=None)):
        raw_token = None

        # Accept from Authorization header OR cookie
        if authorization and authorization.startswith("Bearer "):
            raw_token = authorization.split(" ")[1]
        elif token:
            raw_token = token

        if not raw_token:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Authentication required")

        try:
            payload = jwt.decode(raw_token, SECRET_KEY, algorithms=[ALGORITHM])
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid or expired token")

        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid token payload")

        db = get_db()
        try:
            user = await db["users"].find_one({"_id": ObjectId(user_id)})
        except Exception:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="Invalid user ID")

        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                                detail="User not found")
        if user.get("suspended"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Account suspended")
        if self.require_admin and user.get("role") not in ("admin", "moderator"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                                detail="Admin access required")

        return user


verify_token = TokenVerifier(require_admin=False)
verify_admin  = TokenVerifier(require_admin=True)
