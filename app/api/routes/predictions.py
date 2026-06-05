from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session
from app.schemas import PredictionCreate, PredictionOut
from app.services.match import submit_prediction

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.post("", response_model=PredictionOut)
async def create_prediction(
    data: PredictionCreate, session: AsyncSession = Depends(get_session)
):
    try:
        pred = await submit_prediction(
            session,
            data.user_id,
            data.match_id,
            data.predicted_team_a,
            data.predicted_team_b,
        )
        await session.commit()
        await session.refresh(pred)
        return pred
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
