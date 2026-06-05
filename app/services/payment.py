"""Payment processing and stage enrollment."""

from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.models.participant import StageParticipant
from app.models.stage import Stage
from app.models.referral import Referral
from app.models.user import User
from app.services.prize import (
    calculate_prize_pool,
    calculate_platform_fee,
    calculate_referral_commission,
)


async def create_payment(
    session: AsyncSession,
    user_id: str,
    stage_id: str,
    method: str = "card_transfer",
    invite_code: str | None = None,
) -> Payment:
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise ValueError("Stage not found")
    if stage.status not in ("open", "running"):
        raise ValueError("Stage is not accepting payments")
    if stage.is_private:
        if not invite_code or invite_code.upper() != (stage.invite_code or "").upper():
            raise ValueError("Valid invite code required for this private stage")

    if stage.region == "GLOBAL":
        raise ValueError("Global stages use Solana smart contract. Use /wallet then enter on-chain.")

    existing = await session.execute(
        select(StageParticipant).where(
            StageParticipant.user_id == user_id,
            StageParticipant.stage_id == stage_id,
            StageParticipant.paid.is_(True),
        )
    )
    if existing.scalar_one_or_none():
        raise ValueError("Already enrolled in this stage")

    payment = Payment(
        user_id=user_id,
        stage_id=stage_id,
        amount=stage.entry_fee,
        method=method,
        status="pending",
    )
    session.add(payment)
    await session.flush()
    return payment


async def confirm_payment(session: AsyncSession, payment_id: str) -> Payment:
    payment = await session.get(Payment, payment_id)
    if not payment:
        raise ValueError("Payment not found")
    if payment.status == "confirmed":
        return payment

    payment.status = "confirmed"
    stage = await session.get(Stage, payment.stage_id)
    user = await session.get(User, payment.user_id)

    amount = Decimal(str(payment.amount))
    region = stage.region or "IR"
    stage.total_collected = Decimal(str(stage.total_collected or 0)) + amount
    stage.prize_pool = calculate_prize_pool(stage.total_collected, region)

    participant = await session.execute(
        select(StageParticipant).where(
            StageParticipant.user_id == payment.user_id,
            StageParticipant.stage_id == payment.stage_id,
        )
    )
    p = participant.scalar_one_or_none()
    if not p:
        p = StageParticipant(user_id=payment.user_id, stage_id=payment.stage_id)
        session.add(p)
    p.paid = True

    if user and user.referred_by:
        platform_fee = calculate_platform_fee(amount, region)
        commission = calculate_referral_commission(platform_fee, region)
        referral = await session.execute(
            select(Referral).where(
                Referral.referrer_id == user.referred_by,
                Referral.referred_user_id == user.id,
            )
        )
        ref = referral.scalar_one_or_none()
        if not ref:
            ref = Referral(referrer_id=user.referred_by, referred_user_id=user.id)
            session.add(ref)
        ref.commission_amount = Decimal(str(ref.commission_amount or 0)) + commission

    await session.flush()
    return payment
