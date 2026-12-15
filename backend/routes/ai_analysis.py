"""
AI Analysis route - Resume parsing & skill-gap using Gemini
Python NLP + OOP based resume analyzer
"""
import os
import json
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from middleware.auth import verify_token

router = APIRouter()

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent"


class ResumeAnalysisRequest(BaseModel):
    resumeText: str
    targetRole: Optional[str] = "General"
    targetIndustry: Optional[str] = "General"
    expLevel: Optional[str] = "mid"


class ResumeParser:
    """
    OOP-based resume text processor.
    Handles text cleaning and skill extraction before AI call.
    """

    COMMON_SKILLS = [
        "python", "java", "javascript", "react", "node", "sql", "mongodb",
        "fastapi", "django", "flask", "machine learning", "nlp", "git",
        "docker", "aws", "html", "css", "data structures", "oop",
    ]

    def __init__(self, text: str):
        self.raw = text
        self.cleaned = self._clean(text)

    def _clean(self, text: str) -> str:
        """Remove extra whitespace and limit length."""
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        return "\n".join(lines)[:10000]

    def extract_skills(self) -> list:
        """Simple keyword-based skill extraction."""
        lower = self.cleaned.lower()
        return [s for s in self.COMMON_SKILLS if s in lower]

    def word_count(self) -> int:
        return len(self.cleaned.split())


class GeminiAnalyzer:
    """Calls Gemini API and parses structured JSON response."""

    def __init__(self, api_key: str):
        self.api_key = api_key

    def _build_prompt(self, parser: ResumeParser, role: str,
                      industry: str, exp: str) -> str:
        detected = ", ".join(parser.extract_skills()) or "none detected"
        return f"""You are a world-class resume analyst and career advisor. Analyze the resume below and return ONLY valid JSON.

TARGET ROLE: {role}
TARGET INDUSTRY: {industry}
EXPERIENCE LEVEL: {exp}
PRE-DETECTED SKILLS: {detected}

--- RESUME ---
{parser.cleaned}
--- END RESUME ---

Return ONLY this JSON (no markdown, no explanation):
{{
  "overall_score": 0,
  "confidence": 0.0,
  "score_breakdown": [
    {{"category":"Content Quality","score":0,"max":100}},
    {{"category":"ATS Compatibility","score":0,"max":100}},
    {{"category":"Formatting & Structure","score":0,"max":100}},
    {{"category":"Impact & Achievements","score":0,"max":100}},
    {{"category":"Keyword Optimization","score":0,"max":100}},
    {{"category":"Readability","score":0,"max":100}}
  ],
  "top_issues": [{{"title":"string","severity":"Critical|High|Medium|Low","detail":"string","fix_time":"string"}}],
  "improvements": {{"formatting":["string"],"content":["string"],"skills":["string"],"keywords":["string"]}},
  "ats_report": {{"keywords_present":["string"],"keywords_missing":["string"],"keyword_coverage_pct":0,"advice":"string"}},
  "skill_gap": {{"have":["string"],"missing":["string"],"recommended_courses":["string"]}},
  "rewrites": {{"bullets":[{{"original":"string","improved":"string"}}],"summary_rewrite":"string"}},
  "summary": "string"
}}"""

    async def analyze(self, parser: ResumeParser, role: str,
                      industry: str, exp: str) -> dict:
        prompt = self._build_prompt(parser, role, industry, exp)
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{GEMINI_URL}?key={self.api_key}",
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.3,
                        "maxOutputTokens": 4000,
                        "thinkingConfig": {"thinkingBudget": 0}
                    }
                },
            )
        if resp.status_code == 429:
            raise HTTPException(status_code=429, detail="AI rate limit. Try again later.")
        if not resp.ok:
            raise HTTPException(status_code=500, detail=f"AI service error ({resp.status_code}): {resp.text[:200]}")

        resp_json = resp.json()
        candidates = resp_json.get("candidates", [])
        if not candidates:
            raise HTTPException(status_code=500, detail="AI returned no candidates")

        parts = candidates[0].get("content", {}).get("parts", [])
        # Skip thinking parts, get text part
        raw = ""
        for part in parts:
            if "text" in part:
                raw = part["text"]
                break

        if not raw:
            raise HTTPException(status_code=500, detail="AI returned empty response")

        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> dict:
        """Robust JSON extraction with multiple fallback strategies."""
        for attempt in [
            lambda t: json.loads(t),
            lambda t: json.loads(t.replace("```json", "").replace("```", "").strip()),
            lambda t: json.loads(t[t.index("{"):t.rindex("}") + 1]),
        ]:
            try:
                return attempt(raw)
            except Exception:
                continue
        raise HTTPException(status_code=500, detail="AI returned unparseable response.")


@router.post("/analyze")
async def analyze_resume(req: ResumeAnalysisRequest,
                         current_user: dict = Depends(verify_token)):
    if len(req.resumeText.strip()) < 50:
        raise HTTPException(status_code=400, detail="Resume text too short (min 50 chars)")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="AI service not configured")

    parser = ResumeParser(req.resumeText)
    analyzer = GeminiAnalyzer(api_key)
    result = await analyzer.analyze(parser, req.targetRole, req.targetIndustry, req.expLevel)

    return {"success": True, "result": result}


@router.post("/generate-blog")
async def generate_blog(data: dict, current_user: dict = Depends(verify_token)):
    title = data.get("title", "")
    category = data.get("category", "General")
    if not title:
        raise HTTPException(status_code=400, detail="Title required")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="AI service not configured")

    prompt = (f"Write a professional blog post titled: \"{title}\"\n"
              f"Category: {category}\n"
              "200-500 words. Clear paragraphs. No markdown. Career/tech/education topics only.")

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{GEMINI_URL}?key={api_key}",
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2000}},
        )
    if not resp.ok:
        raise HTTPException(status_code=500, detail="AI service error")

    content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return {"success": True, "content": content}
