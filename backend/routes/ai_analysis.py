"""
AI Analysis route - Resume parsing & skill-gap using Gemini
Python NLP + OOP based resume analyzer
"""
import os
import json
import traceback
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
from middleware.auth import verify_token

router = APIRouter()

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"


class ResumeAnalysisRequest(BaseModel):
    resumeText: str
    targetRole: Optional[str] = "General"
    targetIndustry: Optional[str] = "General"
    expLevel: Optional[str] = "mid"


class ResumeParser:
    """OOP-based resume text processor."""

    COMMON_SKILLS = [
        "python", "java", "javascript", "react", "node", "sql", "mongodb",
        "fastapi", "django", "flask", "machine learning", "nlp", "git",
        "docker", "aws", "html", "css", "data structures", "oop",
    ]

    def __init__(self, text: str):
        self.raw = text
        self.cleaned = self._clean(text)

    def _clean(self, text: str) -> str:
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        return "\n".join(lines)[:8000]

    def extract_skills(self) -> list:
        lower = self.cleaned.lower()
        return [s for s in self.COMMON_SKILLS if s in lower]

    def word_count(self) -> int:
        return len(self.cleaned.split())


class GeminiAnalyzer:
    """Calls Gemini API and parses structured JSON response."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    def _build_prompt(self, parser: ResumeParser, role: str, industry: str, exp: str) -> str:
        detected = ", ".join(parser.extract_skills()) or "none detected"
        return f"""You are a resume analyst. Analyze the resume and return ONLY valid JSON, no markdown, no explanation, no code blocks.

TARGET ROLE: {role}
INDUSTRY: {industry}
EXPERIENCE: {exp}
DETECTED SKILLS: {detected}

RESUME:
{parser.cleaned}

Return ONLY this exact JSON structure:
{{"overall_score":75,"confidence":0.8,"score_breakdown":[{{"category":"Content Quality","score":70,"max":100}},{{"category":"ATS Compatibility","score":65,"max":100}},{{"category":"Formatting & Structure","score":80,"max":100}},{{"category":"Impact & Achievements","score":60,"max":100}},{{"category":"Keyword Optimization","score":70,"max":100}},{{"category":"Readability","score":75,"max":100}}],"top_issues":[{{"title":"Missing quantified achievements","severity":"High","detail":"Add numbers and metrics to your experience","fix_time":"30 mins"}}],"improvements":{{"formatting":["Use consistent bullet points"],"content":["Add more project details"],"skills":["Add relevant certifications"],"keywords":["Include more industry keywords"]}},"ats_report":{{"keywords_present":["python","sql"],"keywords_missing":["kubernetes","terraform"],"keyword_coverage_pct":60,"advice":"Add more role-specific keywords"}},"skill_gap":{{"have":["python","sql","git"],"missing":["kubernetes","terraform"],"recommended_courses":["Docker Mastery","Kubernetes for Developers"]}},"rewrites":{{"bullets":[{{"original":"Worked on backend","improved":"Developed FastAPI backend serving 10k+ daily requests"}}],"summary_rewrite":"Results-driven Python developer with 3 years experience"}},"summary":"Good resume with room for improvement in quantified achievements and keyword optimization"}}"""

    async def analyze(self, parser: ResumeParser, role: str, industry: str, exp: str) -> dict:
        prompt = self._build_prompt(parser, role, industry, exp)
        api_key = self.api_key

        async with httpx.AsyncClient(timeout=90) as client:
            resp = await client.post(
                f"{GEMINI_URL}?key={api_key}",
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.1,
                        "maxOutputTokens": 3000,
                        "responseMimeType": "application/json"
                    }
                },
            )

        if resp.status_code == 429:
            raise HTTPException(status_code=429, detail="AI rate limit. Try again in a moment.")
        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"Gemini error {resp.status_code}: {resp.text[:300]}")

        resp_data = resp.json()
        candidates = resp_data.get("candidates", [])
        if not candidates:
            raise HTTPException(status_code=502, detail="Gemini returned no candidates")

        # Extract text from any part (skip thinking parts)
        raw = ""
        parts = candidates[0].get("content", {}).get("parts", [])
        for part in parts:
            if "text" in part and part["text"].strip():
                raw = part["text"].strip()
                break

        if not raw:
            raise HTTPException(status_code=502, detail="Gemini returned empty text")

        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> dict:
        """Robust JSON extraction."""
        # Try direct parse
        try:
            return json.loads(raw)
        except Exception:
            pass
        # Strip markdown code blocks
        cleaned = raw.replace("```json", "").replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except Exception:
            pass
        # Find first { to last }
        try:
            start = raw.index("{")
            end = raw.rindex("}") + 1
            return json.loads(raw[start:end])
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=f"Could not parse AI response. Raw: {raw[:200]}")


@router.post("/analyze")
async def analyze_resume(req: ResumeAnalysisRequest, current_user: dict = Depends(verify_token)):
    if len(req.resumeText.strip()) < 50:
        raise HTTPException(status_code=400, detail="Resume text too short (min 50 chars)")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set on server")

    try:
        parser = ResumeParser(req.resumeText)
        analyzer = GeminiAnalyzer(api_key)
        result = await analyzer.analyze(parser, req.targetRole, req.targetIndustry, req.expLevel)
        return {"success": True, "result": result}
    except HTTPException:
        raise
    except Exception as e:
        tb = traceback.format_exc()
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)} | {tb[-300:]}")


@router.post("/generate-blog")
async def generate_blog(data: dict, current_user: dict = Depends(verify_token)):
    title = data.get("title", "")
    category = data.get("category", "General")
    if not title:
        raise HTTPException(status_code=400, detail="Title required")

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set on server")

    prompt = (f"Write a professional blog post titled: \"{title}\"\n"
              f"Category: {category}\n"
              "200-500 words. Clear paragraphs. No markdown. Career/tech/education topics only.")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{GEMINI_URL}?key={api_key}",
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1500}},
            )
        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"AI service error {resp.status_code}")
        content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return {"success": True, "content": content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blog generation error: {str(e)}")
