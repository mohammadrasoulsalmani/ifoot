from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin_jwt
from app.core.config import get_settings
from app.core.admin_auth import create_admin_token
from app.models.user import User
from app.models.audit_log import AuditLog
from app.services.audit import log_action

router = APIRouter(prefix="/admin/auth", tags=["admin-auth"])


class AdminLogin(BaseModel):
    admin_id: int
    region_scope: str = "ALL"


class AdminTokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_hours: int
    region_scope: str


@router.post("/login", response_model=AdminTokenOut)
async def admin_login(data: AdminLogin, request: Request, session: AsyncSession = Depends(get_session)):
    settings = get_settings()
    if data.admin_id not in settings.ADMIN_IDS:
        raise HTTPException(status_code=403, detail="Not authorized")

    token = create_admin_token(data.admin_id, data.region_scope)
    await log_action(
        session,
        actor_id=str(data.admin_id),
        action="admin_login",
        region=data.region_scope,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return AdminTokenOut(
        access_token=token,
        expires_hours=settings.ADMIN_TOKEN_EXPIRE_HOURS,
        region_scope=data.region_scope,
    )


@router.get("/audit")
async def audit_logs(
    limit: int = 100,
    region: str | None = None,
    session: AsyncSession = Depends(get_session),
    admin: dict = Depends(verify_admin_jwt),
):
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 500))
    if region:
        stmt = stmt.where(AuditLog.region == region)
    result = await session.execute(stmt)
    return [
        {
            "id": a.id,
            "actor_id": a.actor_id,
            "action": a.action,
            "resource_type": a.resource_type,
            "resource_id": a.resource_id,
            "region": a.region,
            "details": a.details,
            "created_at": a.created_at.isoformat(),
        }
        for a in result.scalars()
    ]
