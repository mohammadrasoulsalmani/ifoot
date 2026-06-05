"""Match deadline reminder notifications via Telegram."""

import logging
from datetime import datetime, timedelta

import httpx
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.match import Match
from app.models.prediction import Prediction
from app.models.participant import StageParticipant
from app.models.user import User

logger = logging.getLogger(__name__)


async def send_telegram_message(telegram_id: int, text: str) -> bool:
    settings = get_settings()
    if not settings.TELEGRAM_BOT_TOKEN:
        return False
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(url, json={"chat_id": telegram_id, "text": text})
            return resp.status_code == 200
    except Exception as e:
        logger.warning("Failed to send telegram message: %s", e)
        return False


async def notify_upcoming_match_deadlines(session: AsyncSession) -> int:
    settings = get_settings()
    now = datetime.utcnow()
    window_start = now + timedelta(minutes=settings.NOTIFY_MINUTES_BEFORE - 5)
    window_end = now + timedelta(minutes=settings.NOTIFY_MINUTES_BEFORE + 5)

    matches = await session.execute(
        select(Match).where(
            Match.status == "upcoming",
            Match.match_time >= window_start,
            Match.match_time <= window_end,
        )
    )
    sent = 0
    for match in matches.scalars():
        participants = await session.execute(
            select(StageParticipant, User)
            .join(User, StageParticipant.user_id == User.id)
            .where(
                StageParticipant.stage_id == match.stage_id,
                StageParticipant.paid.is_(True),
                User.telegram_id.isnot(None),
            )
        )
        for participant, user in participants:
            existing = await session.execute(
                select(Prediction).where(
                    Prediction.user_id == user.id,
                    Prediction.match_id == match.id,
                )
            )
            if existing.scalar_one_or_none():
                continue
            text = (
                f"⏰ Reminder: {match.team_a} vs {match.team_b}\n"
                f"Kickoff: {match.match_time.strftime('%Y-%m-%d %H:%M UTC')}\n"
                f"Submit your prediction with /predict before the deadline!"
            )
            if await send_telegram_message(user.telegram_id, text):
                sent += 1
    return sent
