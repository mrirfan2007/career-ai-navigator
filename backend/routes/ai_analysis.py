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

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-flash-latest",
]
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models/"

APINEX_URL = "https://apinex.bond/v1/chat/completions"
APINEX_MODEL = "free/gemini-3.8-flash"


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
        return f"""You are an expert resume analyst. Carefully read the resume below and analyze it thoroughly. Return ONLY a valid JSON object with no markdown, no code blocks, no explanation.

TARGET ROLE: {role}
INDUSTRY: {industry}
EXPERIENCE LEVEL: {exp}

RESUME TEXT:
{parser.cleaned}

Analyze the actual resume content above and return a JSON object with these exact keys:
- overall_score: integer 0-100 based on actual resume quality
- confidence: float 0-1
- score_breakdown: array of 6 objects with category and score based on ACTUAL resume content
- top_issues: array of real issues found in THIS resume
- improvements: object with formatting, content, skills, keywords arrays based on THIS resume
- ats_report: object with keywords_present (actual skills found), keywords_missing (skills needed for the target role but not in resume), keyword_coverage_pct, advice
- skill_gap: object with have (actual skills in resume), missing (skills needed for target role not in resume), recommended_courses
- rewrites: object with bullets array and summary_rewrite based on ACTUAL resume content
- summary: one sentence summary of THIS resume

The score_breakdown categories must be: Content Quality, ATS Compatibility, Formatting & Structure, Impact & Achievements, Keyword Optimization, Readability"""

    async def analyze(self, parser: ResumeParser, role: str, industry: str, exp: str) -> dict:
        prompt = self._build_prompt(parser, role, industry, exp)
        api_key = os.getenv("APINEX_KEY", "").strip()

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                APINEX_URL,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": APINEX_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an expert resume analyst. Always respond with valid JSON only, no markdown, no code blocks."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.2,
                    "max_tokens": 4000
                },
            )

        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"AI error {resp.status_code}: {resp.text[:200]}")

        raw = resp.json()["choices"][0]["message"]["content"].strip()
        if not raw:
            raise HTTPException(status_code=502, detail="AI returned empty response")
        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> dict:
        try:
            return json.loads(raw)
        except Exception:
            pass
        cleaned = raw.replace("```json", "").replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except Exception:
            pass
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

    api_key = os.getenv("APINEX_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="APINEX_KEY not set on server")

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

    apinex_key = os.getenv("APINEX_KEY", "").strip()
    if not apinex_key:
        raise HTTPException(status_code=500, detail="APINEX_KEY not set on server")

    prompt = (f"Write a professional blog post titled: \"{title}\"\n"
              f"Category: {category}\n"
              "200-500 words. Clear paragraphs. No markdown. Career/tech/education topics only.")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                APINEX_URL,
                headers={"Authorization": f"Bearer {apinex_key}", "Content-Type": "application/json"},
                json={"model": APINEX_MODEL,
                      "messages": [{"role": "user", "content": prompt}],
                      "temperature": 0.7, "max_tokens": 1500},
            )
        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"AI error {resp.status_code}")
        content = resp.json()["choices"][0]["message"]["content"]
        return {"success": True, "content": content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blog generation error: {str(e)}")
