"""JWT tokens and security helpers for user portal access."""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import get_settings

ALGORITHM = "HS256"
SCOPES = ("live", "profile", "me")


def create_user_token(
    user_id: str,
    scope: str,
    stage_id: str | None = None,
    expires_minutes: int | None = None,
) -> str:
    if scope not in SCOPES:
        raise ValueError(f"Invalid scope: {scope}")
    settings = get_settings()
    ttl = expires_minutes or settings.USER_TOKEN_EXPIRE_MINUTES
    payload = {
        "sub": user_id,
        "scope": scope,
        "stage_id": stage_id,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=ttl),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_user_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError as e:
        raise ValueError("Invalid or expired token") from e


def build_page_url(path: str, token: str) -> str:
    settings = get_settings()
    base = settings.APP_BASE_URL.rstrip("/")
    return f"{base}{path}?token={token}"
