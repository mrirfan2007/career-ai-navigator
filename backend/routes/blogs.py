"""
Blog CRUD routes
"""
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from datetime import datetime
from database import get_db
from middleware.auth import verify_token
from models.blog import BlogCreate, BlogDB

router = APIRouter()


def _fmt(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    return doc


@router.get("")
async def get_blogs(current_user: dict = Depends(verify_token)):
    db = get_db()
    cursor = db["blogs"].find().sort("createdAt", -1).limit(50)
    blogs = []
    async for doc in cursor:
        blogs.append(_fmt(doc))
    return {"blogs": blogs}


@router.post("")
async def create_blog(data: BlogCreate, current_user: dict = Depends(verify_token)):
    if len(data.title.strip()) < 3:
        raise HTTPException(status_code=400, detail="Title too short")
    if len(data.content.strip()) < 20:
        raise HTTPException(status_code=400, detail="Content too short")
    db = get_db()
    doc = BlogDB.new(data.title, data.content, data.category,
                     str(current_user["_id"]), current_user["name"])
    result = await db["blogs"].insert_one(doc)
    return {"msg": "Blog published", "id": str(result.inserted_id)}


@router.delete("/{blog_id}")
async def delete_blog(blog_id: str, current_user: dict = Depends(verify_token)):
    db = get_db()
    try:
        oid = ObjectId(blog_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid blog ID")
    blog = await db["blogs"].find_one({"_id": oid})
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    if blog["authorId"] != str(current_user["_id"]) and current_user.get("role") not in ("admin", "moderator"):
        raise HTTPException(status_code=403, detail="Not allowed")
    await db["blogs"].delete_one({"_id": oid})
    return {"msg": "Blog deleted"}


@router.post("/{blog_id}/like")
async def like_blog(blog_id: str, current_user: dict = Depends(verify_token)):
    db = get_db()
    try:
        oid = ObjectId(blog_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid blog ID")
    uid = str(current_user["_id"])
    blog = await db["blogs"].find_one({"_id": oid})
    if not blog:
        raise HTTPException(status_code=404, detail="Blog not found")
    if uid in blog.get("likes", []):
        await db["blogs"].update_one({"_id": oid}, {"$pull": {"likes": uid}})
        return {"msg": "Unliked"}
    await db["blogs"].update_one({"_id": oid}, {"$addToSet": {"likes": uid}})
    return {"msg": "Liked"}
