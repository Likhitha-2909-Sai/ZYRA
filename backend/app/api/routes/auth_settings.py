from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import (
    bearer_scheme,
    create_session_cookie_token,
    get_current_user,
    get_or_create_user,
    verify_firebase_token,
)
from app.database.session import get_db
from app.models.models import User
from app.schemas.schemas import EmailValidationRequest, SettingsOut, SettingsUpdate, UserOut
from app.services.email_validator import validate_real_email

router = APIRouter(tags=["Auth & Settings"])


@router.get("/auth/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/auth/validate-email")
def validate_email_endpoint(payload: EmailValidationRequest):
    """Verifies email syntax, non-dummy local-part, live DNS MX servers, and SMTP probe."""
    try:
        normalized = validate_real_email(payload.email, check_mx=True, check_smtp=True)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc))
    return {"valid": True, "normalized_email": normalized}


@router.post("/auth/session/cookie", response_model=UserOut)
def establish_session_cookie(
    response: Response,
    credentials_obj: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Exchanges a verified Bearer token (Firebase or Dev) for a persistent HttpOnly HTTP session cookie."""
    if not credentials_obj or not credentials_obj.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization token required to establish session cookie.",
        )
    decoded = verify_firebase_token(credentials_obj.credentials, settings)
    user = get_or_create_user(db, decoded)
    cookie_token = create_session_cookie_token(
        {"uid": user.firebase_uid, "email": user.email, "name": user.display_name},
        settings,
    )
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=cookie_token,
        max_age=settings.SESSION_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.effective_cookie_secure,
        samesite=settings.effective_cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key="zyra_lang",
        value=user.preferred_language or "en",
        max_age=settings.SESSION_COOKIE_MAX_AGE_SECONDS,
        httponly=False,
        secure=settings.effective_cookie_secure,
        samesite=settings.effective_cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key="zyra_theme",
        value=user.theme_preference or "light",
        max_age=settings.SESSION_COOKIE_MAX_AGE_SECONDS,
        httponly=False,
        secure=settings.effective_cookie_secure,
        samesite=settings.effective_cookie_samesite,
        path="/",
    )
    return user


@router.post("/auth/session/logout")
def clear_session_cookie(
    response: Response,
    settings: Settings = Depends(get_settings),
):
    """Clears server session cookies cleanly on sign-out."""
    response.delete_cookie(key=settings.SESSION_COOKIE_NAME, path="/")
    return {"logged_out": True}


@router.get("/settings", response_model=SettingsOut)
def get_user_settings(
    current_user: User = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    return SettingsOut(
        preferred_language=current_user.preferred_language,
        theme_preference=current_user.theme_preference,
        username=current_user.username,
        display_name=current_user.display_name,
        llm_provider=settings.LLM_PROVIDER,
        llm_model=settings.LLM_MODEL,
        llm_configured=settings.llm_configured,
        firebase_configured=settings.firebase_configured,
    )


@router.put("/settings", response_model=SettingsOut)
def update_user_settings(
    payload: SettingsUpdate,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if payload.preferred_language is not None:
        current_user.preferred_language = payload.preferred_language
        response.set_cookie(
            key="zyra_lang",
            value=payload.preferred_language,
            max_age=settings.SESSION_COOKIE_MAX_AGE_SECONDS,
            httponly=False,
            secure=settings.effective_cookie_secure,
            samesite=settings.effective_cookie_samesite,
            path="/",
        )
    if payload.theme_preference is not None:
        current_user.theme_preference = payload.theme_preference
        response.set_cookie(
            key="zyra_theme",
            value=payload.theme_preference,
            max_age=settings.SESSION_COOKIE_MAX_AGE_SECONDS,
            httponly=False,
            secure=settings.effective_cookie_secure,
            samesite=settings.effective_cookie_samesite,
            path="/",
        )
    if payload.display_name is not None:
        current_user.display_name = payload.display_name.strip()
    if payload.username is not None:
        clean_username = payload.username.strip().lower()
        existing = (
            db.query(User)
            .filter(User.username == clean_username, User.user_id != current_user.user_id)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="That username is already taken.",
            )
        current_user.username = clean_username

    db.commit()
    db.refresh(current_user)
    return SettingsOut(
        preferred_language=current_user.preferred_language,
        theme_preference=current_user.theme_preference,
        username=current_user.username,
        display_name=current_user.display_name,
        llm_provider=settings.LLM_PROVIDER,
        llm_model=settings.LLM_MODEL,
        llm_configured=settings.llm_configured,
        firebase_configured=settings.firebase_configured,
    )
