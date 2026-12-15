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
        api_key = self.api_key
        last_error = "No models available"

        for model in GEMINI_MODELS:
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    resp = await client.post(
                        f"{GEMINI_BASE}{model}:generateContent?key={api_key}",
                        json={
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 4000}
                        },
                    )
                if resp.status_code == 503:
                    last_error = f"{model} unavailable (503)"
                    continue
                if resp.status_code == 429:
                    last_error = f"{model} rate limited (429)"
                    continue
                if not resp.is_success:
                    last_error = f"{model} error {resp.status_code}: {resp.text[:100]}"
                    continue

                raw = ""
                parts = resp.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
                for part in parts:
                    if "text" in part and part["text"].strip():
                        raw = part["text"].strip()
                        break

                if not raw:
                    last_error = f"{model} returned empty"
                    continue

                return self._parse(raw)

            except Exception as e:
                last_error = f"{model} exception: {str(e)[:80]}"
                continue

        raise HTTPException(status_code=503, detail=f"All Gemini models unavailable. Last error: {last_error}")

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
            last_err = "no models"
            for model in GEMINI_MODELS:
                resp = await client.post(
                    f"{GEMINI_BASE}{model}:generateContent?key={api_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}],
                          "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1500}},
                )
                if resp.status_code in (503, 429):
                    last_err = f"{model} {resp.status_code}"
                    continue
                if not resp.is_success:
                    last_err = f"{model} {resp.status_code}"
                    continue
                content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return {"success": True, "content": content}
            raise HTTPException(status_code=503, detail=f"All models unavailable: {last_err}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blog generation error: {str(e)}")
