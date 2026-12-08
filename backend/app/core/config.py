from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ZYRA — Workshop Feedback Sentiment & Theme Analyzer"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-me-in-production"
    CORS_ORIGINS: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173,"
        "http://localhost:5174,"
        "http://127.0.0.1:5174,"
        "https://zyra-bu2wsmp9v-ctrla.vercel.app,"
        "https://zyra-git-main-ctrla.vercel.app"
    )
    CORS_ORIGIN_REGEX: str = ""

    DATABASE_URL: str = "sqlite:///./workshop_feedback.db"

    UPLOAD_DIR: str = "../uploads"
    REPORT_DIR: str = "../generated_reports"
    # 0 means unlimited file size
    MAX_UPLOAD_SIZE_MB: int = 0

    # Configurable LLM provider (default: Grok / xAI OpenAI-compatible API)
    LLM_PROVIDER: str = "grok"
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.x.ai/v1"
    LLM_MODEL: str = "grok-3-mini"
    LLM_SECONDARY_MODEL: str = ""
    LLM_EMBEDDING_MODEL: str = ""
    LLM_TIMEOUT_SECONDS: int = 90
    LLM_MAX_OUTPUT_TOKENS: int = 850
    EMBEDDING_BACKEND: str = "auto"

    # Firebase Admin SDK
    FIREBASE_CREDENTIALS_PATH: str = ""
    FIREBASE_CREDENTIALS_JSON: str = ""
    FIREBASE_PROJECT_ID: str = ""
    ALLOW_DEV_AUTH_BYPASS: bool = False

    # HTTP Session & Preference Cookies
    SESSION_COOKIE_NAME: str = "zyra_session"
    SESSION_COOKIE_MAX_AGE_SECONDS: int = 7 * 24 * 3600
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    @property
    def resolved_database_url(self) -> str:
        url = (self.DATABASE_URL or "").strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def is_production(self) -> bool:
        return (self.APP_ENV or "").lower().strip() == "production"

    @property
    def effective_cookie_secure(self) -> bool:
        return True if self.is_production else bool(self.COOKIE_SECURE)

    @property
    def effective_cookie_samesite(self) -> str:
        if self.is_production and self.COOKIE_SAMESITE.lower() == "lax":
            return "none"
        return self.COOKIE_SAMESITE

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        if self.MAX_UPLOAD_SIZE_MB <= 0:
            return 0
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def resolved_upload_dir(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = Path(__file__).resolve().parents[2] / self.UPLOAD_DIR
        p.mkdir(parents=True, exist_ok=True)
        return p.resolve()

    @property
    def resolved_report_dir(self) -> Path:
        p = Path(self.REPORT_DIR)
        if not p.is_absolute():
            p = Path(__file__).resolve().parents[2] / self.REPORT_DIR
        p.mkdir(parents=True, exist_ok=True)
        return p.resolve()

    @property
    def llm_configured(self) -> bool:
        key = (self.LLM_API_KEY or "").strip()
        return bool(key) and key != "your-grok-api-key-here"

    @property
    def firebase_configured(self) -> bool:
        return bool(
            (self.FIREBASE_CREDENTIALS_PATH or "").strip()
            or (self.FIREBASE_CREDENTIALS_JSON or "").strip()
            or ((self.FIREBASE_PROJECT_ID or "").strip() and self.FIREBASE_PROJECT_ID != "your-firebase-project-id")
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
