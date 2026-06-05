"""Leaderboard calculation with Redis caching."""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import cache_get, cache_set, cache_delete, leaderboard_cache_key
from app.models.prediction import Prediction
from app.models.match import Match
from app.models.participant import StageParticipant
from app.models.user import User

CACHE_TTL = 300


async def recalculate_stage_leaderboard(session: AsyncSession, stage_id: str) -> None:
    stmt = (
        select(
            Prediction.user_id,
            func.coalesce(func.sum(Prediction.points), 0).label("total"),
        )
        .join(Match, Prediction.match_id == Match.id)
        .where(Match.stage_id == stage_id)
        .group_by(Prediction.user_id)
    )
    result = await session.execute(stmt)
    totals = {row.user_id: int(row.total) for row in result}

    participants = await session.execute(
        select(StageParticipant).where(StageParticipant.stage_id == stage_id)
    )
    for participant in participants.scalars():
        participant.total_points = totals.get(participant.user_id, 0)

    await cache_delete(leaderboard_cache_key(stage_id))


async def get_leaderboard(
    session: AsyncSession, stage_id: str, limit: int = 50, use_cache: bool = True
) -> list[dict]:
    cache_key = leaderboard_cache_key(stage_id)
    if use_cache:
        cached = await cache_get(cache_key)
        if cached is not None:
            return cached[:limit]

    stmt = (
        select(StageParticipant, User)
        .join(User, StageParticipant.user_id == User.id)
        .where(
            StageParticipant.stage_id == stage_id,
            StageParticipant.paid.is_(True),
        )
        .order_by(StageParticipant.total_points.desc(), StageParticipant.created_at.asc())
        .limit(max(limit, 50))
    )
    result = await session.execute(stmt)
    rows = []
    for rank, (participant, user) in enumerate(result, start=1):
        rows.append(
            {
                "rank": rank,
                "user_id": user.id,
                "username": user.username or user.full_name or "Anonymous",
                "total_points": participant.total_points,
            }
        )

    if use_cache:
        await cache_set(cache_key, rows, ttl=CACHE_TTL)
    return rows[:limit]
