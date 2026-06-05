"""Admin JWT authentication."""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import get_settings

ADMIN_ALGORITHM = "HS256"


def create_admin_token(admin_id: int, region: str = "ALL") -> str:
    settings = get_settings()
    payload = {
        "sub": str(admin_id),
        "role": "admin",
        "region_scope": region,
        "exp": datetime.now(timezone.utc) + timedelta(hours=settings.ADMIN_TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ADMIN_ALGORITHM)


def decode_admin_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[ADMIN_ALGORITHM])
    except JWTError as e:
        raise ValueError("Invalid admin token") from e
