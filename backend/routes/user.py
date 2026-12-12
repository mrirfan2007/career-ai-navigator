"""
User profile routes
"""
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from datetime import datetime
from database import get_db
from middleware.auth import verify_token

router = APIRouter()


def _fmt(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "name": user.get("name", ""),
        "email": user.get("email", ""),
        "role": user.get("role", "user"),
        "profileImage": user.get("profileImage", ""),
        "loginCount": user.get("loginCount", 0),
        "createdAt": str(user.get("createdAt", "")),
        "settings": user.get("settings", {}),
    }


@router.get("/me")
async def get_me(current_user: dict = Depends(verify_token)):
    return {"user": _fmt(current_user)}


@router.put("/profile")
async def update_profile(data: dict, current_user: dict = Depends(verify_token)):
    db = get_db()
    allowed = {}
    if "name" in data and len(data["name"].strip()) >= 2:
        allowed["name"] = data["name"].strip()
    if "profileImage" in data:
        allowed["profileImage"] = data["profileImage"]
    if not allowed:
        raise HTTPException(status_code=400, detail="Nothing to update")
    allowed["updatedAt"] = datetime.utcnow()
    await db["users"].update_one({"_id": current_user["_id"]}, {"$set": allowed})
    return {"msg": "Profile updated"}


@router.put("/settings")
async def update_settings(data: dict, current_user: dict = Depends(verify_token)):
    db = get_db()
    await db["users"].update_one(
        {"_id": current_user["_id"]},
        {"$set": {"settings": data, "updatedAt": datetime.utcnow()}}
    )
    return {"msg": "Settings saved"}
