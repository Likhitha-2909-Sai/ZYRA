import base64
import hashlib
import hmac
import json
import logging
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


def init_firebase(settings: Settings) -> bool:
    global _firebase_initialized
    if _firebase_initialized or firebase_admin._apps:
        _firebase_initialized = True
        return True

    try:
        if settings.FIREBASE_CREDENTIALS_JSON.strip():
            cred_dict = json.loads(settings.FIREBASE_CREDENTIALS_JSON)
            cred = credentials.Certificate(cred_dict)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            return True

        if settings.FIREBASE_CREDENTIALS_PATH.strip() and Path(settings.FIREBASE_CREDENTIALS_PATH).is_file():
            cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            return True

        if settings.FIREBASE_PROJECT_ID.strip() and settings.FIREBASE_PROJECT_ID != "your-firebase-project-id":
            firebase_admin.initialize_app(options={"projectId": settings.FIREBASE_PROJECT_ID})
            _firebase_initialized = True
            return True
    except Exception as exc:
        logger.warning("Firebase Admin initialization failed: %s", exc)
        return False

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
            detail="Firebase authentication is not configured on the server. Set FIREBASE_CREDENTIALS_PATH or FIREBASE_PROJECT_ID in backend/.env.",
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
        logger.warning("Invalid Firebase ID token: %s", exc)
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
