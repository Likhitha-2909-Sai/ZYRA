import base64
import hashlib
import hmac
import json
import logging
import threading
import time
import os
from pathlib import Path
from typing import Optional

import firebase_admin
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.models import Organization, User

logger = logging.getLogger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)

_firebase_initialized = False
_firebase_lock = threading.Lock()


def _parse_firebase_credentials_json(raw_json: str) -> dict:
    """
    Safely parses FIREBASE_CREDENTIALS_JSON from environment variables across Windows/Linux/Render.
    Handles surrounding quotes, double-encoded JSON strings, base64 payloads, unescaped newlines,
    and double-escaped `\\\\n` sequences in `private_key`.
    """
    cleaned = (raw_json or "").strip()
    if (cleaned.startswith("'") and cleaned.endswith("'")) or (
        cleaned.startswith('"') and cleaned.endswith('"') and not cleaned.lstrip().startswith('{"')
    ):
        cleaned = cleaned[1:-1].strip()

    # Optional base64-encoded service account JSON support
    if cleaned and not cleaned.startswith("{"):
        try:
            decoded_bytes = base64.b64decode(cleaned, validate=True)
            candidate = decoded_bytes.decode("utf-8").strip()
            if candidate.startswith("{"):
                cleaned = candidate
        except Exception:
            pass

    parsed = json.loads(cleaned, strict=False)
    if isinstance(parsed, str):
        parsed = json.loads(parsed, strict=False)
    if not isinstance(parsed, dict):
        raise ValueError("FIREBASE_CREDENTIALS_JSON must decode to a JSON object.")

    pk = parsed.get("private_key")
    if isinstance(pk, str) and "\\n" in pk:
        parsed["private_key"] = pk.replace("\\n", "\n")

    return parsed


def _resolve_credentials_path(raw_path: str) -> Optional[Path]:
    """Resolves absolute or backend-relative Firebase credentials paths reliably regardless of CWD."""
    cleaned = (raw_path or "").strip()
    if not cleaned:
        return None
    direct = Path(cleaned).expanduser()
    if direct.is_file():
        return direct.resolve()
    backend_root = Path(__file__).resolve().parents[2]
    rel = (backend_root / direct).resolve()
    if rel.is_file():
        return rel
    return None


def _safe_app_init(cred=None, options: Optional[dict] = None) -> bool:
    global _firebase_initialized
    try:
        if cred is not None and options:
            firebase_admin.initialize_app(cred, options=options)
        elif cred is not None:
            firebase_admin.initialize_app(cred)
        elif options:
            firebase_admin.initialize_app(options=options)
        else:
            firebase_admin.initialize_app()
        _firebase_initialized = True
        return True
    except ValueError:
        # Handle benign race if the default app was already initialized
        if firebase_admin._apps:
            _firebase_initialized = True
            return True
        raise


def init_firebase(settings: Settings) -> bool:
    """
    Thread-safe, idempotent Firebase Admin SDK initializer.
    Tries FIREBASE_CREDENTIALS_JSON, then FIREBASE_CREDENTIALS_PATH, then FIREBASE_PROJECT_ID,
    isolating exceptions per source so one broken/absent option does not block valid fallbacks
    and never logging secret key contents.
    """
    global _firebase_initialized
    if _firebase_initialized and firebase_admin._apps:
        return True

    with _firebase_lock:
        if firebase_admin._apps:
            _firebase_initialized = True
            return True

        project_id = (settings.FIREBASE_PROJECT_ID or "").strip()
        app_options = {"projectId": project_id} if (project_id and project_id != "your-firebase-project-id") else None

        raw_json = (settings.FIREBASE_CREDENTIALS_JSON or "").strip()
        if raw_json:
            try:
                cred_dict = _parse_firebase_credentials_json(raw_json)
                if not project_id and cred_dict.get("project_id"):
                    app_options = {"projectId": str(cred_dict["project_id"]).strip()}
                cred = credentials.Certificate(cred_dict)
                if _safe_app_init(cred=cred, options=app_options):
                    logger.info("Firebase Admin SDK initialized via FIREBASE_CREDENTIALS_JSON.")
                    return True
            except Exception as exc:
                logger.error(
                    "Firebase Admin init via FIREBASE_CREDENTIALS_JSON failed (%s: %s). Checking fallback options.",
                    type(exc).__name__,
                    str(exc)[:180],
                )

        raw_path = (settings.FIREBASE_CREDENTIALS_PATH or "").strip()
        if raw_path:
            resolved_path = _resolve_credentials_path(raw_path)
            if resolved_path is None:
                logger.warning("FIREBASE_CREDENTIALS_PATH file not found at '%s'. Checking fallback options.", raw_path)
            else:
                try:
                    cred = credentials.Certificate(str(resolved_path))
                    if _safe_app_init(cred=cred, options=app_options):
                        logger.info("Firebase Admin SDK initialized via FIREBASE_CREDENTIALS_PATH.")
                        return True
                except Exception as exc:
                    logger.error(
                        "Firebase Admin init via FIREBASE_CREDENTIALS_PATH failed (%s: %s). Checking fallback options.",
                        type(exc).__name__,
                        str(exc)[:180],
                    )

        if app_options:
            try:
                if _safe_app_init(options=app_options):
                    logger.warning(
                        "Firebase Admin SDK initialized with FIREBASE_PROJECT_ID only (no service account credentials). "
                        "Token verification requires FIREBASE_CREDENTIALS_JSON or FIREBASE_CREDENTIALS_PATH."
                    )
                    return True
            except Exception as exc:
                logger.error(
                    "Firebase Admin init via FIREBASE_PROJECT_ID failed (%s: %s).",
                    type(exc).__name__,
                    str(exc)[:180],
                )

        return False


def create_session_cookie_token(decoded_user: dict, settings: Settings, ttl_seconds: Optional[int] = None) -> str:
    max_age = ttl_seconds or settings.SESSION_COOKIE_MAX_AGE_SECONDS
    payload = {
        "uid": decoded_user.get("uid") or decoded_user.get("sub"),
        "email": decoded_user.get("email"),
        "name": decoded_user.get("name"),
        "exp": int(time.time()) + int(max_age),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"zyra-sess:{b64}.{sig_b64}"


def verify_session_cookie_token(token: str, settings: Settings) -> dict:
    body = token[len("zyra-sess:") :]
    if "." not in body:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed session cookie.")
    b64, sig_b64 = body.split(".", 1)
    expected_sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
    if not hmac.compare_digest(sig_b64, expected_b64):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session cookie signature.")
    padded = b64 + "=" * (-len(b64) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Corrupted session cookie.") from exc
    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.")
    uid = str(payload.get("uid") or "").strip()
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session cookie claims.")
    return {"uid": uid, "email": payload.get("email"), "name": payload.get("name")}


def verify_firebase_token(token: str, settings: Settings) -> dict:
    if token.startswith("zyra-sess:"):
        return verify_session_cookie_token(token, settings)

    if settings.ALLOW_DEV_AUTH_BYPASS and settings.APP_ENV in {"development", "test"} and token.startswith("dev-token:"):
        parts = token.split(":", 2)
        uid = parts[1] if len(parts) > 1 and parts[1] else "dev-user-1"
        email = parts[2] if len(parts) > 2 and parts[2] else f"{uid}@example.local"
        return {"uid": uid, "email": email, "name": uid, "email_verified": True}

    if not init_firebase(settings):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase authentication is not configured on the server. Set FIREBASE_CREDENTIALS_JSON, FIREBASE_CREDENTIALS_PATH, or FIREBASE_PROJECT_ID.",
        )

    try:
        decoded = firebase_auth.verify_id_token(token, check_revoked=False, clock_skew_seconds=60)
        provider = (decoded.get("firebase") or {}).get("sign_in_provider")
        if provider == "password" and not decoded.get("email_verified", False):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Please verify your real email address via the verification link sent to your inbox before accessing ZYRA.",
            )
        return decoded
    except HTTPException:
        raise
    except Exception as exc:
        if "DefaultCredentialsError" in type(exc).__name__ or "default credentials" in str(exc).lower():
            logger.error("Firebase Admin missing service account credentials during token verification (%s).", type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Firebase service account credentials (FIREBASE_CREDENTIALS_JSON or FIREBASE_CREDENTIALS_PATH) are invalid or missing on the server.",
            )
        logger.warning("Invalid Firebase ID token (%s): %s", type(exc).__name__, exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired authentication token: {exc}",
        )


def get_or_create_user(db: Session, decoded_token: dict) -> User:
    uid = decoded_token.get("uid") or decoded_token.get("sub")
    phone = decoded_token.get("phone_number")
    email = decoded_token.get("email") or (f"{phone.lstrip('+')}@phone.zyra.local" if phone else f"{uid}@firebase.local")
    display_name = decoded_token.get("name") or phone or email.split("@")[0]

    user = db.query(User).filter(User.firebase_uid == uid).first()
    if not user and phone:
        user = db.query(User).filter(User.phone_number == phone).first()
    if not user:
        user = db.query(User).filter(User.email == email).first()

    if not user:
        user = User(
            firebase_uid=uid,
            email=email,
            phone_number=phone,
            display_name=display_name,
        )
        db.add(user)
        db.flush()

        default_org = Organization(
            name=f"{display_name}'s Workspace",
            owner_id=user.user_id,
        )
        db.add(default_org)
        db.commit()
        db.refresh(user)
    else:
        changed = False
        if user.firebase_uid != uid:
            user.firebase_uid = uid
            changed = True
        if phone and not user.phone_number:
            user.phone_number = phone
            changed = True
        org = db.query(Organization).filter(Organization.owner_id == user.user_id).first()
        if not org:
            db.add(Organization(name=f"{user.display_name or user.email}'s Workspace", owner_id=user.user_id))
            changed = True
        if changed:
            db.commit()
            db.refresh(user)

    return user


def get_current_user(
    request: Request,
    credentials_obj: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> User:
    token = credentials_obj.credentials if (credentials_obj and credentials_obj.credentials) else None
    if not token:
        token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
        )

    decoded = verify_firebase_token(token, settings)
    return get_or_create_user(db, decoded)
