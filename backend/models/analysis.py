"""
Analysis model - stores resume scan results
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


class AnalysisSave(BaseModel):
    resumeText: str
    targetRole: Optional[str] = "General"
    targetIndustry: Optional[str] = "General"
    expLevel: Optional[str] = "mid"
    result: dict


class AnalysisDB:
    """Handles Analysis document structure for MongoDB."""

    @staticmethod
    def new(user_id: str, resume_text: str, target_role: str,
            target_industry: str, exp_level: str, result: dict) -> dict:
        return {
            "userId": user_id,
            "resumeText": resume_text[:5000],  # store first 5k chars
            "targetRole": target_role,
            "targetIndustry": target_industry,
            "expLevel": exp_level,
            "overallScore": result.get("overall_score", 0),
            "result": result,
            "createdAt": datetime.utcnow(),
        }
