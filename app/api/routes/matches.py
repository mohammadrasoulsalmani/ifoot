from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin
from app.models.match import Match
from app.schemas import MatchCreate, MatchOut, MatchResultUpdate
from app.services.match import set_match_result

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("", response_model=MatchOut)
async def create_match(
    data: MatchCreate,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    match = Match(
        stage_id=data.stage_id,
        team_a=data.team_a,
        team_b=data.team_b,
        match_time=data.match_time,
        status="upcoming",
    )
    session.add(match)
    await session.commit()
    await session.refresh(match)
    return match


@router.patch("/{match_id}/result", response_model=MatchOut)
async def update_match_result(
    match_id: str,
    data: MatchResultUpdate,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    try:
        match = await set_match_result(
            session, match_id, data.result_team_a, data.result_team_b
        )
        await session.commit()
        await session.refresh(match)
        return match
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
