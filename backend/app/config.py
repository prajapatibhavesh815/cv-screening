import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DATABASE_DIR = DATA_DIR

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)


import sys

# Ensure both project root and backend dir are in sys.path
_base_dir = str(BASE_DIR)
_backend_dir = str(BASE_DIR / "backend")
if _base_dir not in sys.path:
    sys.path.insert(0, _base_dir)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    API_PORT: int = 8002
    API_HOST: str = "0.0.0.0"

    # AI Model (Modern Google Gen AI SDK)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    # Sentence Transformers Embedding Model
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Email Settings (Safe Mock Mode by default)
    EMAIL_MOCK_MODE: bool = True
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "recruitment@example.com"
    SMTP_FROM_NAME: str = "Seawind Solution"
    HR_NOTIFICATION_EMAIL: str = "recruitment-team@example.com"

    # Evaluation Thresholds
    SHORTLIST_THRESHOLD: float = 75.0
    REJECT_THRESHOLD: float = 40.0

    # Hybrid Scoring Weights (Must sum to 1.0)
    WEIGHT_SKILLS: float = 0.35
    WEIGHT_EXPERIENCE: float = 0.25
    WEIGHT_PROJECTS: float = 0.20
    WEIGHT_EDUCATION: float = 0.10
    WEIGHT_SEMANTIC: float = 0.10

    # Security & Access Control
    CORS_ALLOW_ORIGINS: str = "http://localhost:8501,http://127.0.0.1:8501"
    API_KEY: str = ""  # Optional API key for mutation endpoints (X-API-Key)

    def get_cors_origins(self) -> list[str]:
        if not self.CORS_ALLOW_ORIGINS:
            return ["http://localhost:8501"]
        return [origin.strip() for origin in self.CORS_ALLOW_ORIGINS.split(",") if origin.strip()]

    # Database
    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'recruitment.db').resolve().as_posix()}"

    def get_resolved_db_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("sqlite:///"):
            path_part = url[len("sqlite:///"):]
            p = Path(path_part)
            if not p.is_absolute():
                p = (DATA_DIR / p.name).resolve()
            p.parent.mkdir(parents=True, exist_ok=True)
            return f"sqlite:///{p.as_posix()}"
        return url


settings = Settings()
