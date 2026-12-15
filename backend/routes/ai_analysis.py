"""
AI Analysis route - Resume parsing & skill-gap using Groq (Llama 3.3 70B)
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

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"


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


class GroqAnalyzer:
    """Calls Groq API (Llama 3.3 70B) and parses structured JSON response."""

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

        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                GROQ_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a professional resume analyst. Always respond with valid JSON only, no markdown."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.1,
                    "max_tokens": 3000,
                    "response_format": {"type": "json_object"}
                },
            )

        if resp.status_code == 429:
            raise HTTPException(status_code=429, detail="AI rate limit. Try again in a moment.")
        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"Groq error {resp.status_code}: {resp.text[:300]}")

        raw = resp.json()["choices"][0]["message"]["content"].strip()
        if not raw:
            raise HTTPException(status_code=502, detail="Groq returned empty response")

        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> dict:
        """Robust JSON extraction."""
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

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set on server")

    try:
        parser = ResumeParser(req.resumeText)
        analyzer = GroqAnalyzer(api_key)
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

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not set on server")

    prompt = (f"Write a professional blog post titled: \"{title}\"\n"
              f"Category: {category}\n"
              "200-500 words. Clear paragraphs. No markdown. Career/tech/education topics only.")

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                GROQ_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": [
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 1500
                },
            )
        if not resp.is_success:
            raise HTTPException(status_code=502, detail=f"AI service error {resp.status_code}")
        content = resp.json()["choices"][0]["message"]["content"]
        return {"success": True, "content": content}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Blog generation error: {str(e)}")
