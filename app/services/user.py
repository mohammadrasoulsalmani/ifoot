"""User registration and referral management."""

import secrets
import string
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.referral import Referral


def _generate_referral_code(length: int = 8) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


async def register_user(
    session: AsyncSession,
    *,
    telegram_id: int | None = None,
    bale_id: str | None = None,
    username: str | None = None,
    full_name: str | None = None,
    referral_code: str | None = None,
) -> User:
    if telegram_id:
        existing = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = existing.scalar_one_or_none()
        if user:
            if username:
                user.username = username
            if full_name:
                user.full_name = full_name
            return user

    if bale_id:
        existing = await session.execute(select(User).where(User.bale_id == bale_id))
        user = existing.scalar_one_or_none()
        if user:
            if username:
                user.username = username
            if full_name:
                user.full_name = full_name
            return user

    referred_by_id = None
    if referral_code:
        ref_result = await session.execute(
            select(User).where(User.referral_code == referral_code.upper())
        )
        referrer = ref_result.scalar_one_or_none()
        if referrer:
            referred_by_id = referrer.id

    code = _generate_referral_code()
    while True:
        dup = await session.execute(select(User).where(User.referral_code == code))
        if not dup.scalar_one_or_none():
            break
        code = _generate_referral_code()

    user = User(
        telegram_id=telegram_id,
        bale_id=bale_id,
        username=username,
        full_name=full_name,
        referral_code=code,
        referred_by=referred_by_id,
    )
    session.add(user)
    await session.flush()

    if referred_by_id:
        session.add(Referral(referrer_id=referred_by_id, referred_user_id=user.id))

    return user


async def get_user_by_telegram(session: AsyncSession, telegram_id: int) -> User | None:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def get_user_by_bale(session: AsyncSession, bale_id: str) -> User | None:
    result = await session.execute(select(User).where(User.bale_id == bale_id))
    return result.scalar_one_or_none()
