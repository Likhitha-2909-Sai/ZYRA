from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import analysis, auth_settings, chat, comparisons, events, reports, uploads
from app.core.config import get_settings
from app.core.logging_config import setup_logging
from app.core.security import init_firebase
from app.database.session import Base, engine

settings = get_settings()
setup_logging(settings.DEBUG)


def _ensure_sqlite_migrations() -> None:
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(comparisons)")).fetchall()]
        if cols and "motive" not in cols:
            conn.execute(text("ALTER TABLE comparisons ADD COLUMN motive TEXT"))
        user_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(users)")).fetchall()]
        if user_cols and "phone_number" not in user_cols:
            conn.execute(text("ALTER TABLE users ADD COLUMN phone_number VARCHAR(30)"))
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_phone_number ON users (phone_number)"))
        upload_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(uploads)")).fetchall()]
        if upload_cols and "progress_message" not in upload_cols:
            conn.execute(text("ALTER TABLE uploads ADD COLUMN progress_message VARCHAR(255)"))
        if upload_cols:
            # Recover gracefully if the backend restarted mid-analysis
            conn.execute(
                text(
                    "UPDATE uploads SET processing_status = 'confirmed', "
                    "progress_message = 'Previous run interrupted by restart — ready to run again' "
                    "WHERE processing_status = 'processing'"
                )
            )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_migrations()
    settings.resolved_upload_dir
    settings.resolved_report_dir
    init_firebase(settings)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-powered open-ended workshop feedback sentiment, aspect, theme, and comparison analytics platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=(settings.CORS_ORIGIN_REGEX or None),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception):
    origin = request.headers.get("origin", "")
    headers = {}
    if origin in settings.cors_origin_list:
        headers["Access-Control-Allow-Origin"] = origin
        headers["Access-Control-Allow-Credentials"] = "true"
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)[:300]}"},
        headers=headers,
    )


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app_name": settings.APP_NAME,
        "app_env": settings.APP_ENV,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "llm_configured": settings.llm_configured,
        "firebase_configured": settings.firebase_configured,
        "dev_auth_bypass": settings.ALLOW_DEV_AUTH_BYPASS and not settings.is_production,
    }


app.include_router(auth_settings.router, prefix="/api")
app.include_router(events.router, prefix="/api")
app.include_router(uploads.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")
app.include_router(comparisons.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
