"""
Career AI - Intelligent Career Navigator & Skill Gap Analyzer
Python FastAPI Backend
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import pathlib

load_dotenv()

from database import connect_db, close_db
from routes import auth, user, analysis, blogs, admin
from routes import ai_analysis

# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    await connect_db()
    yield
    await close_db()

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Career AI - Intelligent Career Navigator",
    description="Python-based resume parsing and skill-gap analyzer",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
)

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
ALLOWED_ORIGINS = [
    "http://localhost:8000",
    "http://localhost:3000",
    "http://127.0.0.1:8000",
    "https://career-ai-navigator.onrender.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Security headers middleware
# ---------------------------------------------------------------------------
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdnjs.cloudflare.com https://www.gstatic.com https://apis.google.com; "
        "style-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com; "
        "img-src 'self' data: https: blob:; "
        "font-src 'self' https://cdnjs.cloudflare.com; "
        "connect-src 'self' https://generativelanguage.googleapis.com https://identitytoolkit.googleapis.com https://securetoken.googleapis.com https://*.onrender.com; "
        "frame-src 'none';"
    )
    return response

# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------
app.include_router(auth.router,        prefix="/api/auth",        tags=["Auth"])
app.include_router(user.router,        prefix="/api/user",        tags=["User"])
app.include_router(analysis.router,    prefix="/api/analysis",    tags=["Analysis"])
app.include_router(ai_analysis.router, prefix="/api/ai-analysis", tags=["AI Analysis"])
app.include_router(blogs.router,       prefix="/api/blogs",       tags=["Blogs"])
app.include_router(admin.router,       prefix="/api/admin",       tags=["Admin"])

# ---------------------------------------------------------------------------
# Serve frontend static files
# ---------------------------------------------------------------------------
BASE_DIR = pathlib.Path(__file__).parent.parent  # project root

app.mount("/css",     StaticFiles(directory=str(BASE_DIR / "css")),  name="css")
app.mount("/js",      StaticFiles(directory=str(BASE_DIR / "js")),   name="js")
app.mount("/pages",   StaticFiles(directory=str(BASE_DIR / "pages")),name="pages")

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/login.html")

@app.get("/login.html", include_in_schema=False)
async def login_page():
    return FileResponse(str(BASE_DIR / "login.html"))

@app.get("/signup.html", include_in_schema=False)
async def signup_page():
    return FileResponse(str(BASE_DIR / "signup.html"))

@app.get("/main.html", include_in_schema=False)
async def main_page():
    return FileResponse(str(BASE_DIR / "main.html"))
