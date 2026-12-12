"""
Admin routes - user management
"""
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from datetime import datetime
from database import get_db
from middleware.auth import verify_admin

router = APIRouter()


@router.get("/users")
async def list_users(limit: int = 50, current_user: dict = Depends(verify_admin)):
    db = get_db()
    cursor = db["users"].find({}, {"password": 0}).sort("createdAt", -1).limit(limit)
    users = []
    async for u in cursor:
        u["_id"] = str(u["_id"])
        users.append(u)
    return {"users": users}


@router.put("/users/{user_id}/suspend")
async def suspend_user(user_id: str, current_user: dict = Depends(verify_admin)):
    db = get_db()
    try:
        oid = ObjectId(user_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    await db["users"].update_one(
        {"_id": oid},
        {"$set": {"suspended": True, "suspendedAt": datetime.utcnow(),
                  "suspendedBy": str(current_user["_id"])}}
    )
    return {"msg": "User suspended"}


@router.put("/users/{user_id}/unsuspend")
async def unsuspend_user(user_id: str, current_user: dict = Depends(verify_admin)):
    db = get_db()
    try:
        oid = ObjectId(user_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    await db["users"].update_one({"_id": oid}, {"$set": {"suspended": False}})
    return {"msg": "User unsuspended"}


@router.get("/stats")
async def admin_stats(current_user: dict = Depends(verify_admin)):
    db = get_db()
    total_users = await db["users"].count_documents({})
    total_analyses = await db["analyses"].count_documents({})
    total_blogs = await db["blogs"].count_documents({})
    return {"totalUsers": total_users, "totalAnalyses": total_analyses, "totalBlogs": total_blogs}
