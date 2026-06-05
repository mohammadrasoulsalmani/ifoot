"""User portal data — live prize pool, leaderboard, profile links."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_user_token, build_page_url
from app.models.stage import Stage
from app.models.participant import StageParticipant
from app.models.user import User
from app.models.region import Region, REGION_CONFIG
from app.services.solana.service import solana_service
from app.services.leaderboard import get_leaderboard
from app.services.prize import get_prize_splits


def _mask_name(name: str | None, user_id: str) -> str:
    if name and len(name) > 2:
        return name[:2] + "***"
    return f"Player-{user_id[:4]}"


async def get_live_stage_data(session: AsyncSession, stage_id: str) -> dict:
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise ValueError("Stage not found")

    pool = Decimal(str(stage.prize_pool or 0))
    collected = Decimal(str(stage.total_collected or 0))
    participants = await session.scalar(
        select(func.count())
        .select_from(StageParticipant)
        .where(StageParticipant.stage_id == stage_id, StageParticipant.paid.is_(True))
    )

    board = await get_leaderboard(session, stage_id, limit=50, use_cache=True)
    for entry in board:
        entry["username"] = _mask_name(entry.get("username"), entry["user_id"])
        entry.pop("user_id", None)

    region = stage.region or "IR"
    cfg = REGION_CONFIG.get(Region(region), REGION_CONFIG[Region.IR])

    pool_display = float(collected)
    pool_sol = None
    if region == Region.GLOBAL.value:
        chain_pool = await solana_service.get_pool_state(stage)
        pool_display = chain_pool.pool_sol
        pool_sol = chain_pool.pool_sol

    first_pct = 20 if region == Region.GLOBAL.value else 50
    second_pct = 15 if region == Region.GLOBAL.value else 30
    third_pct = 12 if region == Region.GLOBAL.value else 20

    return {
        "stage": {
            "id": stage.id,
            "name": stage.name_en or stage.name if region == Region.GLOBAL.value else stage.name,
            "status": stage.status,
            "region": region,
        },
        "prize": {
            "total_collected": float(collected),
            "prize_pool": float(pool) if region == Region.IR.value else pool_display,
            "prize_pool_sol": pool_sol,
            "first_prize": float(pool * Decimal("0.50")) if region == Region.IR.value else pool_display * first_pct / 100,
            "second_prize": float(pool * Decimal("0.30")) if region == Region.IR.value else pool_display * second_pct / 100,
            "third_prize": float(pool * Decimal("0.20")) if region == Region.IR.value else pool_display * third_pct / 100,
            "participants": participants or 0,
            "currency": cfg["currency"],
            "platform_fee_percent": cfg["platform_fee_percent"],
            "prize_percent": cfg["prize_percent"],
            "top_winners": cfg["top_winners"],
        },
        "leaderboard": board,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


async def get_user_me_data(session: AsyncSession, user_id: str) -> dict:
    from app.models.prediction import Prediction
    from app.models.payout import Payout
    from app.models.referral import Referral

    user = await session.get(User, user_id)
    if not user:
        raise ValueError("User not found")

    pred_count = await session.scalar(
        select(func.count()).select_from(Prediction).where(Prediction.user_id == user_id)
    )
    total_points = await session.scalar(
        select(func.coalesce(func.sum(Prediction.points), 0)).where(Prediction.user_id == user_id)
    )
    earnings = await session.scalar(
        select(func.coalesce(func.sum(Payout.amount), 0)).where(Payout.user_id == user_id)
    )

    participants = await session.execute(
        select(StageParticipant, Stage)
        .join(Stage, StageParticipant.stage_id == Stage.id)
        .where(StageParticipant.user_id == user_id, StageParticipant.paid.is_(True))
    )
    ranks = []
    for p, stage in participants:
        better = await session.scalar(
            select(func.count())
            .select_from(StageParticipant)
            .where(
                StageParticipant.stage_id == stage.id,
                StageParticipant.paid.is_(True),
                StageParticipant.total_points > p.total_points,
            )
        )
        region = stage.region or "IR"
        splits = get_prize_splits(region)
        pool = Decimal(str(stage.prize_pool or 0))
        rank = (better or 0) + 1
        estimated = 0.0
        if rank in splits:
            estimated = float(pool * Decimal(str(splits[rank])) / Decimal(100))
        ranks.append(
            {
                "stage_name": stage.name_en or stage.name if region == "GLOBAL" else stage.name,
                "stage_id": stage.id,
                "region": region,
                "rank": rank,
                "total_points": p.total_points,
                "prize_pool": float(pool),
                "estimated_prize": estimated,
            }
        )

    return {
        "display_name": user.display_name or user.full_name or user.username,
        "profile_completed": bool(user.profile_completed),
        "region": user.region or "IR",
        "referral_code": user.referral_code,
        "total_predictions": pred_count or 0,
        "total_points": int(total_points or 0),
        "total_earnings": float(earnings or 0),
        "stage_ranks": ranks,
    }


def generate_live_link(user_id: str, stage_id: str) -> str:
    token = create_user_token(user_id, "live", stage_id)
    return build_page_url(f"/u/live/{stage_id}", token)


def generate_profile_link(user_id: str) -> str:
    token = create_user_token(user_id, "profile")
    return build_page_url("/u/profile", token)


def generate_me_link(user_id: str) -> str:
    token = create_user_token(user_id, "me")
    return build_page_url("/u/me", token)
