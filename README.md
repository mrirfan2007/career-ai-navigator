# Career AI — Intelligent Career Navigator & Skill Gap Analyzer

A full-stack web application that parses a candidate's resume, compares the extracted profile against target job-role requirements, identifies skill gaps, and generates a personalized learning roadmap — powered by a Python (FastAPI) backend and Google Gemini AI.

**Live app:** https://career-ai-navigator-j3b0.onrender.com

## What it does

1. **Resume parsing** — the user uploads a resume (text input), and the backend extracts skills, experience and education signals from the raw text.
2. **Skill-gap identification** — the parsed profile is compared against the requirements of a target job role; missing and matching skills are listed with severity levels.
3. **Personalized learning roadmap** — for every missing skill, the engine recommends relevant technical resources and practice steps.
4. **Progress tracking** — every analysis is stored per user, so scores and skill gaps can be tracked over time from the Analytics dashboard.
5. **Career blogs** — an AI-assisted blog section where Gemini drafts career-guidance posts that users can read, like and manage.

## Highlights (engineering)

- **Python OOP backend** — modular route handlers, models and middleware built on FastAPI with class-based organization.
- **Structured data handling** — resume text is normalized into a strict JSON contract (scores, issues, skill gaps, roadmap) before storage.
- **Robust exception handling** — every layer validates and degrades cleanly: malformed AI responses are re-parsed with multiple fallback strategies, never crash the API.
- **Async MongoDB access** — `motor` client with connection pooling and index-backed lookups.
- **Secure authentication** — email/password accounts with Argon2 password hashing and JWT bearer tokens; password hashes are never exposed.
- **Admin panel** — role-based access control with suspend/unsuspend and platform statistics.

## Tech stack

| Layer | Technology |
|---|---|
| Language | Python 3 |
| Backend framework | FastAPI + Uvicorn (ASGI) |
| Data validation | Pydantic |
| Database | MongoDB Atlas (Motor async driver) |
| Authentication | JWT (python-jose) + Argon2 password hashing |
| AI engine | Google Gemini API (`gemini-3.5-flash-lite`) |
| HTTP client | httpx (async) |
| Frontend | HTML / CSS / minimal UI JavaScript |
| Hosting | Render.com (auto-deploy from GitHub) |

## Project structure

```
backend/
├── main.py                 # FastAPI app entry point, CORS, static serving
├── database.py             # MongoDB connection setup
├── create_admin.py         # Admin bootstrap script
├── middleware/
│   └── auth.py             # JWT verification middleware
├── models/
│   ├── user.py             # User schema (role, settings, login stats)
│   ├── analysis.py         # Resume analysis records
│   └── blog.py             # Blog posts and likes
└── routes/
    ├── auth.py             # /api/auth        — signup, login, logout
    ├── user.py             # /api/user         — profile, settings
    ├── analysis.py         # /api/analysis     — save/history/stats
    ├── ai_analysis.py      # /api/ai-analysis — analyze, generate-blog
    ├── blogs.py            # /api/blogs        — CRUD + likes
    └── admin.py            # /api/admin        — users, suspend, stats
css/  js/  pages/           # frontend assets
login.html  main.html  signup.html
```

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/signup` | Create account |
| POST | `/api/auth/login` | Login, returns JWT |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/user/me` | Current user profile |
| PUT | `/api/user/profile` | Update profile |
| PUT | `/api/user/settings` | Update preferences |
| POST | `/api/ai-analysis/analyze` | Resume analysis via Gemini |
| POST | `/api/ai-analysis/generate-blog` | AI blog generation |
| POST | `/api/analysis` | Save an analysis |
| GET | `/api/analysis/history` | User's analysis history |
| GET | `/api/analysis/stats` | User's aggregate stats |
| GET/POST | `/api/blogs` | List / create blogs |
| DELETE | `/api/blogs/{id}` | Delete a blog |
| POST | `/api/blogs/{id}/like` | Like a blog |
| GET | `/api/admin/users` | Admin: list users |
| PUT | `/api/admin/users/{id}/suspend` | Admin: suspend user |
| GET | `/api/admin/stats` | Admin: platform stats |

## Running locally

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 5000
```

Create a `backend/.env` with:

```
MONGO_URI=<MongoDB Atlas connection string>
GEMINI_API_KEY=<Google Gemini API key>
SECRET_KEY=<random secret for JWT signing>
DB_NAME=career_ai
```

Admin bootstrap:

```bash
python create_admin.py
```

## Deployment

The app is deployed on **Render.com** (free tier) with auto-deploy from this repository:

- **Root directory:** `backend`
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`

Environment variables (`MONGO_URI`, `GEMINI_API_KEY`, `SECRET_KEY`, `DB_NAME`) are configured in the Render dashboard; no secrets are committed.

## Security notes

- Passwords stored as Argon2 hashes — original passwords are never recoverable.
- JWT bearer tokens protect every user and admin route.
- Suspended accounts are rejected at the middleware layer.
- Secrets live only in environment variables (`backend/.env` is git-ignored).
