import re

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_user_token
from app.core.rate_limit import check_rate_limit
from app.core.config import get_settings
from app.models.user import User
from app.services.user_pages import get_live_stage_data, get_user_me_data

router = APIRouter(prefix="/u", tags=["user-portal"])

PHONE_RE = re.compile(r"^(\+98|0)?9\d{9}$")


class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=2, max_length=64)
    phone: str | None = Field(default=None, max_length=20)


@router.get("/live/{stage_id}")
async def live_data(
    stage_id: str,
    request: Request,
    token_data: dict = Depends(verify_user_token("live")),
    session: AsyncSession = Depends(get_session),
):
    settings = get_settings()
    await check_rate_limit(request, "u-live", settings.RATE_LIMIT_PER_MINUTE, 60)

    token_stage = token_data.get("stage_id")
    if token_stage and token_stage != stage_id:
        raise HTTPException(status_code=403, detail="Token not valid for this stage")

    try:
        return await get_live_stage_data(session, stage_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/live/{stage_id}/stream")
async def live_stream(
    stage_id: str,
    request: Request,
    token_data: dict = Depends(verify_user_token("live")),
    session: AsyncSession = Depends(get_session),
):
    """Server-Sent Events for real-time live pool + top 50."""
    token_stage = token_data.get("stage_id")
    if token_stage and token_stage != stage_id:
        raise HTTPException(status_code=403, detail="Token not valid for this stage")

    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            try:
                data = await get_live_stage_data(session, stage_id)
                yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
            except Exception:
                yield f"data: {json.dumps({'error': 'unavailable'})}\n\n"
            await asyncio.sleep(10)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/me")
async def me_data(
    request: Request,
    token_data: dict = Depends(verify_user_token("me")),
    session: AsyncSession = Depends(get_session),
):
    settings = get_settings()
    await check_rate_limit(request, "u-me", settings.RATE_LIMIT_PER_MINUTE, 60)
    try:
        return await get_user_me_data(session, token_data["sub"])
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/profile")
async def profile_data(
    request: Request,
    token_data: dict = Depends(verify_user_token("profile")),
    session: AsyncSession = Depends(get_session),
):
    settings = get_settings()
    await check_rate_limit(request, "u-profile-get", settings.RATE_LIMIT_PER_MINUTE, 60)
    user = await session.get(User, token_data["sub"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "display_name": user.display_name or user.full_name or "",
        "phone": user.phone or "",
        "profile_completed": bool(user.profile_completed),
    }


@router.patch("/profile")
async def update_profile(
    data: ProfileUpdate,
    request: Request,
    token_data: dict = Depends(verify_user_token("profile")),
    session: AsyncSession = Depends(get_session),
):
    settings = get_settings()
    await check_rate_limit(request, "u-profile-patch", 10, 60)

    if data.phone and not PHONE_RE.match(data.phone.replace(" ", "")):
        raise HTTPException(status_code=400, detail="Invalid phone number format")

    user = await session.get(User, token_data["sub"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.display_name = data.display_name.strip()
    if data.phone:
        user.phone = data.phone.replace(" ", "")
    user.profile_completed = True
    await session.commit()
    return {"status": "ok", "profile_completed": True}
