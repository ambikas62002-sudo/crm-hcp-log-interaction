"""
AI-First CRM HCP Module — FastAPI Application
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routers import hcps, interactions, agent, follow_ups

settings = get_settings()

# ─────────────────────────────────────────────
# App Instance
# ─────────────────────────────────────────────

app = FastAPI(
    title="AI-First CRM — HCP Module API",
    description=(
        "FastAPI backend for the pharmaceutical field rep CRM. "
        "Powered by LangGraph + Groq (gemma2-9b-it)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─────────────────────────────────────────────
# CORS
# ─────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Startup
# ─────────────────────────────────────────────

@app.on_event("startup")
async def on_startup():
    init_db()
    # Seed sample data on first run
    try:
        from app.seed import seed
        seed()
    except Exception as exc:
        print(f"Seed skipped: {exc}")


# ─────────────────────────────────────────────
# Routers
# ─────────────────────────────────────────────

app.include_router(hcps.router, prefix="/api/v1")
app.include_router(interactions.router, prefix="/api/v1")
app.include_router(agent.router, prefix="/api/v1")
app.include_router(follow_ups.router, prefix="/api/v1")


# ─────────────────────────────────────────────
# Health Check
# ─────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "AI-First CRM HCP Module"}


@app.get("/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "groq_configured": bool(settings.GROQ_API_KEY),
        "model": settings.GROQ_MODEL_PRIMARY,
    }
