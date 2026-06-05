from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin
from app.models.user import User
from app.models.stage import Stage
from app.models.match import Match
from app.models.payment import Payment
from app.models.tournament import Tournament
from app.models.prediction import Prediction
from app.models.participant import StageParticipant
from app.models.referral import Referral
from app.models.payout import Payout
from app.schemas import AdminStats, UserDashboard, UserOut

router = APIRouter(tags=["dashboard"])


@router.get("/admin/stats", response_model=AdminStats)
async def admin_stats(
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    users = await session.scalar(select(func.count()).select_from(User))
    stages = await session.scalar(select(func.count()).select_from(Stage))
    matches = await session.scalar(select(func.count()).select_from(Match))
    pending = await session.scalar(
        select(func.count()).select_from(Payment).where(Payment.status == "pending")
    )
    collected = await session.scalar(
        select(func.coalesce(func.sum(Stage.total_collected), 0)).select_from(Stage)
    )
    tournaments = await session.scalar(
        select(func.count()).select_from(Tournament).where(Tournament.status == "active")
    )
    return AdminStats(
        total_users=users or 0,
        total_stages=stages or 0,
        total_matches=matches or 0,
        pending_payments=pending or 0,
        total_collected=float(collected or 0),
        active_tournaments=tournaments or 0,
    )


@router.get("/admin/users", response_model=list[UserOut])
async def admin_list_users(
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    result = await session.execute(select(User).order_by(User.created_at.desc()).limit(200))
    return result.scalars().all()


@router.get("/admin/payments/pending", response_model=list)
async def admin_pending_payments(
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    result = await session.execute(
        select(Payment).where(Payment.status == "pending").order_by(Payment.created_at.desc())
    )
    payments = result.scalars().all()
    return [
        {
            "id": p.id,
            "user_id": p.user_id,
            "stage_id": p.stage_id,
            "amount": float(p.amount),
            "method": p.method,
            "gateway": p.gateway,
            "transaction_id": p.transaction_id,
            "receipt_note": p.receipt_note,
            "created_at": p.created_at.isoformat(),
        }
        for p in payments
    ]


@router.get("/users/{user_id}/dashboard", response_model=UserDashboard)
async def user_dashboard(user_id: str, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="User not found")

    pred_count = await session.scalar(
        select(func.count()).select_from(Prediction).where(Prediction.user_id == user_id)
    )
    total_points = await session.scalar(
        select(func.coalesce(func.sum(Prediction.points), 0)).where(Prediction.user_id == user_id)
    )
    earnings = await session.scalar(
        select(func.coalesce(func.sum(Payout.amount), 0)).where(Payout.user_id == user_id)
    )
    ref_commission = await session.scalar(
        select(func.coalesce(func.sum(Referral.commission_amount), 0)).where(
            Referral.referrer_id == user_id
        )
    )
    ref_count = await session.scalar(
        select(func.count()).select_from(Referral).where(Referral.referrer_id == user_id)
    )

    participants = await session.execute(
        select(StageParticipant, Stage)
        .join(Stage, StageParticipant.stage_id == Stage.id)
        .where(StageParticipant.user_id == user_id, StageParticipant.paid.is_(True))
    )
    stage_ranks = []
    for participant, stage in participants:
        rank_q = await session.scalar(
            select(func.count())
            .select_from(StageParticipant)
            .where(
                StageParticipant.stage_id == stage.id,
                StageParticipant.paid.is_(True),
                StageParticipant.total_points > participant.total_points,
            )
        )
        stage_ranks.append(
            {
                "stage_id": stage.id,
                "stage_name": stage.name,
                "total_points": participant.total_points,
                "rank": (rank_q or 0) + 1,
            }
        )

    return UserDashboard(
        user_id=user.id,
        username=user.username or user.full_name,
        referral_code=user.referral_code,
        total_predictions=pred_count or 0,
        total_points=int(total_points or 0),
        total_earnings=float(earnings or 0),
        referral_commission=float(ref_commission or 0),
        referrals_count=ref_count or 0,
        stage_ranks=stage_ranks,
    )
