"""
Analysis history routes
"""
from fastapi import APIRouter, Depends, HTTPException
from bson import ObjectId
from database import get_db
from middleware.auth import verify_token
from models.analysis import AnalysisSave, AnalysisDB

router = APIRouter()


@router.post("")
async def save_analysis(data: AnalysisSave, current_user: dict = Depends(verify_token)):
    db = get_db()
    doc = AnalysisDB.new(
        str(current_user["_id"]),
        data.resumeText,
        data.targetRole,
        data.targetIndustry,
        data.expLevel,
        data.result,
    )
    result = await db["analyses"].insert_one(doc)
    return {"msg": "Analysis saved", "id": str(result.inserted_id)}


@router.get("/history")
async def get_history(current_user: dict = Depends(verify_token)):
    db = get_db()
    cursor = db["analyses"].find(
        {"userId": str(current_user["_id"])},
        {"resumeText": 0}
    ).sort("createdAt", -1).limit(20)
    items = []
    async for doc in cursor:
        doc["_id"] = str(doc["_id"])
        items.append(doc)
    return {"analyses": items}


@router.get("/stats")
async def get_stats(current_user: dict = Depends(verify_token)):
    db = get_db()
    uid = str(current_user["_id"])
    total = await db["analyses"].count_documents({"userId": uid})
    pipeline = [
        {"$match": {"userId": uid}},
        {"$group": {"_id": None, "avg": {"$avg": "$overallScore"}, "max": {"$max": "$overallScore"}}}
    ]
    agg = await db["analyses"].aggregate(pipeline).to_list(1)
    avg_score = round(agg[0]["avg"], 1) if agg else 0
    best_score = agg[0]["max"] if agg else 0
    return {"total": total, "avgScore": avg_score, "bestScore": best_score}
