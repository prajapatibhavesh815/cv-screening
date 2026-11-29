from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings, UPLOAD_DIR
from app.models.database import init_db
from app.controllers.screening_controller import router as screening_router
from app.controllers.candidate_controller import router as candidate_router
from app.controllers.email_controller import router as email_router
from app.controllers.analytics_controller import router as analytics_router
from app.utils.logger import get_logger

logger = get_logger("main")

# Ensure database tables exist
init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database
    logger.info("Initializing database tables...")
    init_db()
    logger.info("Database initialized successfully.")
    yield
    # Shutdown
    logger.info("Shutting down AI Recruitment API service.")


app = FastAPI(
    title="AI-Based CV Screening & Email Automation API",
    description="Intelligent recruitment automation system using OCR, NLP/LLM matching, and automated candidate/HR email notifications.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration: strict explicit origins from env (default http://localhost:8501)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(screening_router)
app.include_router(candidate_router)
app.include_router(email_router)
app.include_router(analytics_router)


@app.get("/api/system/config")
def get_system_config():
    """Return non-sensitive system status and configuration for frontend settings UI (Bug 14)."""
    has_gemini_key = bool(settings.GEMINI_API_KEY and len(settings.GEMINI_API_KEY.strip()) > 10)
    return {
        "gemini_configured": has_gemini_key,
        "gemini_model": settings.GEMINI_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL_NAME,
        "email_mock_mode": settings.EMAIL_MOCK_MODE,
        "hr_notification_email": settings.HR_NOTIFICATION_EMAIL,
        "shortlist_threshold": settings.SHORTLIST_THRESHOLD,
        "reject_threshold": settings.REJECT_THRESHOLD,
    }


@app.get("/")
def root():
    return {
        "service": "AI-Based CV Screening & Email Automation System",
        "status": "healthy",
        "mock_email_mode": settings.EMAIL_MOCK_MODE,
        "docs_url": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=True)
