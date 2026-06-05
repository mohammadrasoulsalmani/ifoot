import secrets
import string

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin
from app.models.stage import Stage
from app.models.match import Match
from app.schemas import (
    StageCreate,
    StageOut,
    StageUpdate,
    MatchCreate,
    MatchOut,
    MatchResultUpdate,
    LeaderboardEntry,
    PrizePayout,
)
from app.services.match import set_match_result
from app.services.leaderboard import get_leaderboard
from app.services.prize import distribute_prizes

router = APIRouter(prefix="/stages", tags=["stages"])


def _gen_invite_code() -> str:
    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))


@router.get("", response_model=list[StageOut])
async def list_stages(
    region: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(Stage).order_by(Stage.created_at)
    if region:
        stmt = stmt.where(Stage.region == region.upper())
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=StageOut)
async def create_stage(
    data: StageCreate,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    invite_code = data.invite_code
    if data.is_private and not invite_code:
        invite_code = _gen_invite_code()
    stage = Stage(
        name=data.name,
        entry_fee=data.entry_fee,
        tournament_id=data.tournament_id,
        is_private=data.is_private,
        invite_code=invite_code if data.is_private else None,
        region=data.region,
        name_en=data.name_en,
        entry_fee_lamports=str(data.entry_fee_lamports) if data.entry_fee_lamports else None,
        ends_at=data.ends_at,
        on_chain_status="registered" if data.region == "GLOBAL" else None,
        status="open",
    )
    session.add(stage)
    await session.commit()
    await session.refresh(stage)
    return stage


@router.patch("/{stage_id}", response_model=StageOut)
async def update_stage(
    stage_id: str,
    data: StageUpdate,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")
    if data.name is not None:
        stage.name = data.name
    if data.status is not None:
        stage.status = data.status
    if data.entry_fee is not None:
        stage.entry_fee = data.entry_fee
    await session.commit()
    await session.refresh(stage)
    return stage


@router.get("/{stage_id}", response_model=StageOut)
async def get_stage(stage_id: str, session: AsyncSession = Depends(get_session)):
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")
    return stage


@router.get("/{stage_id}/matches", response_model=list[MatchOut])
async def list_stage_matches(stage_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Match).where(Match.stage_id == stage_id).order_by(Match.match_time)
    )
    return result.scalars().all()


@router.post("/{stage_id}/finish", response_model=list[PrizePayout])
async def finish_stage(
    stage_id: str,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")
    stage.status = "finished"
    payouts = await distribute_prizes(session, stage_id)
    await session.commit()
    return payouts


@router.get("/{stage_id}/leaderboard", response_model=list[LeaderboardEntry])
async def stage_leaderboard(stage_id: str, session: AsyncSession = Depends(get_session)):
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise HTTPException(status_code=404, detail="Stage not found")
    return await get_leaderboard(session, stage_id)
