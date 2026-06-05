from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin
from app.models.tournament import Tournament
from app.models.stage import Stage
from app.schemas import TournamentCreate, TournamentOut, StageOut

router = APIRouter(prefix="/tournaments", tags=["tournaments"])


@router.get("", response_model=list[TournamentOut])
async def list_tournaments(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Tournament).order_by(Tournament.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=TournamentOut)
async def create_tournament(
    data: TournamentCreate,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    existing = await session.execute(select(Tournament).where(Tournament.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Slug already exists")
    tournament = Tournament(
        name=data.name,
        slug=data.slug,
        league=data.league,
        description=data.description,
    )
    session.add(tournament)
    await session.commit()
    await session.refresh(tournament)
    return tournament


@router.get("/{tournament_id}", response_model=TournamentOut)
async def get_tournament(tournament_id: str, session: AsyncSession = Depends(get_session)):
    tournament = await session.get(Tournament, tournament_id)
    if not tournament:
        raise HTTPException(status_code=404, detail="Tournament not found")
    return tournament


@router.get("/{tournament_id}/stages", response_model=list[StageOut])
async def tournament_stages(tournament_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Stage).where(Stage.tournament_id == tournament_id).order_by(Stage.created_at)
    )
    return result.scalars().all()
