from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session
from app.models.user import User
from app.models.prediction import Prediction
from app.schemas import UserRegister, UserOut, PredictionCreate, PredictionOut
from app.services.user import register_user

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/register", response_model=UserOut)
async def register(data: UserRegister, session: AsyncSession = Depends(get_session)):
    if not data.telegram_id and not data.bale_id:
        raise HTTPException(status_code=400, detail="telegram_id or bale_id required")
    user = await register_user(
        session,
        telegram_id=data.telegram_id,
        bale_id=data.bale_id,
        username=data.username,
        full_name=data.full_name,
        referral_code=data.referral_code,
    )
    await session.commit()
    await session.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
async def get_user(user_id: str, session: AsyncSession = Depends(get_session)):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/{user_id}/predictions", response_model=list[PredictionOut])
async def user_predictions(user_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Prediction).where(Prediction.user_id == user_id)
    )
    return result.scalars().all()
