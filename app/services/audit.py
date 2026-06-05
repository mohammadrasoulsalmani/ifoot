"""Admin audit logging."""

import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def log_action(
    session: AsyncSession,
    *,
    actor_id: str,
    action: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    region: str | None = None,
    details: dict | None = None,
    ip_address: str | None = None,
    actor_type: str = "admin",
) -> None:
    entry = AuditLog(
        actor_id=actor_id,
        actor_type=actor_type,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        region=region,
        details=json.dumps(details) if details else None,
        ip_address=ip_address,
    )
    session.add(entry)
