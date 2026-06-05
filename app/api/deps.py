from fastapi import Depends, HTTPException, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_user_token
from app.core.admin_auth import decode_admin_token

settings = get_settings()


async def get_session() -> AsyncSession:
    async for session in get_db():
        yield session


async def verify_admin(x_admin_id: str = Header(default=None)) -> int:
    """Legacy header auth — prefer JWT."""
    if not x_admin_id:
        raise HTTPException(status_code=401, detail="Admin authentication required")
    try:
        admin_id = int(x_admin_id)
    except ValueError:
        raise HTTPException(status_code=403, detail="Invalid admin header")
    if admin_id not in settings.ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Not authorized")
    return admin_id


async def verify_admin_jwt(authorization: str = Header(...)) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    try:
        payload = decode_admin_token(authorization[7:])
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid admin token")
    if int(payload["sub"]) not in settings.ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Not authorized")
    return payload


async def verify_admin_any(
    authorization: str | None = Header(default=None),
    x_admin_id: str | None = Header(default=None),
) -> int:
    if authorization and authorization.startswith("Bearer "):
        payload = await verify_admin_jwt(authorization)
        return int(payload["sub"])
    return await verify_admin(x_admin_id)  # type: ignore[arg-type]


def verify_user_token(required_scope: str):
    async def _verify(
        authorization: str | None = Header(default=None),
        token: str | None = Query(default=None),
    ) -> dict:
        raw = None
        if authorization and authorization.startswith("Bearer "):
            raw = authorization[7:]
        elif token:
            raw = token
        if not raw:
            raise HTTPException(status_code=401, detail="Access token required")
        try:
            payload = decode_user_token(raw)
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        if payload.get("scope") != required_scope:
            raise HTTPException(status_code=403, detail="Insufficient token scope")
        return payload

    return _verify
