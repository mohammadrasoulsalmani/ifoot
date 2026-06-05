"""Match result processing and prediction scoring."""

from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.match import Match
from app.models.prediction import Prediction
from app.models.participant import StageParticipant
from app.services.scoring import score_prediction
from app.services.leaderboard import recalculate_stage_leaderboard


async def submit_prediction(
    session: AsyncSession,
    user_id: str,
    match_id: str,
    predicted_a: int,
    predicted_b: int,
) -> Prediction:
    match = await session.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")
    if match.status != "upcoming":
        raise ValueError("Match is no longer open for predictions")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if now >= match.match_time:
        raise ValueError("Prediction deadline has passed")

    participant = await session.execute(
        select(StageParticipant).where(
            StageParticipant.user_id == user_id,
            StageParticipant.stage_id == match.stage_id,
            StageParticipant.paid.is_(True),
        )
    )
    if not participant.scalar_one_or_none():
        raise ValueError("You must pay the stage entry fee before predicting")

    existing = await session.execute(
        select(Prediction).where(
            Prediction.user_id == user_id,
            Prediction.match_id == match_id,
        )
    )
    pred = existing.scalar_one_or_none()
    if pred:
        pred.predicted_team_a = predicted_a
        pred.predicted_team_b = predicted_b
        pred.status = "pending"
    else:
        pred = Prediction(
            user_id=user_id,
            match_id=match_id,
            predicted_team_a=predicted_a,
            predicted_team_b=predicted_b,
        )
        session.add(pred)

    await session.flush()
    return pred


async def set_match_result(
    session: AsyncSession,
    match_id: str,
    result_a: int,
    result_b: int,
) -> Match:
    match = await session.get(Match, match_id)
    if not match:
        raise ValueError("Match not found")

    match.result_team_a = result_a
    match.result_team_b = result_b
    match.status = "finished"

    predictions = await session.execute(
        select(Prediction).where(Prediction.match_id == match_id)
    )
    for pred in predictions.scalars():
        result = score_prediction(
            pred.predicted_team_a,
            pred.predicted_team_b,
            result_a,
            result_b,
        )
        pred.points = result.points
        pred.status = "scored"

    await recalculate_stage_leaderboard(session, match.stage_id)
    await session.flush()
    return match
