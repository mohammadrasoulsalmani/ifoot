from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin
from app.core.config import get_settings
from app.schemas import PaymentCreate, PaymentOut, PaymentInitiate, PaymentReceiptSubmit, GatewayInitOut
from app.services.payment import create_payment, confirm_payment
from app.services.gateway import initiate_gateway_payment, verify_gateway_payment, submit_manual_receipt

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentOut)
async def request_payment(
    data: PaymentCreate, session: AsyncSession = Depends(get_session)
):
    try:
        payment = await create_payment(
            session, data.user_id, data.stage_id, data.method, data.invite_code
        )
        await session.commit()
        await session.refresh(payment)
        return payment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/initiate", response_model=GatewayInitOut)
async def initiate_payment(
    data: PaymentInitiate, session: AsyncSession = Depends(get_session)
):
    try:
        payment = await create_payment(
            session, data.user_id, data.stage_id, "gateway", data.invite_code
        )
        result = await initiate_gateway_payment(session, payment, data.gateway)
        await session.commit()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{payment_id}/receipt", response_model=PaymentOut)
async def submit_receipt(
    payment_id: str,
    data: PaymentReceiptSubmit,
    session: AsyncSession = Depends(get_session),
):
    try:
        payment = await submit_manual_receipt(session, payment_id, data.receipt_note)
        await session.commit()
        await session.refresh(payment)
        return payment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/gateway/mock/{transaction_id}", response_class=HTMLResponse)
async def mock_gateway_pay(transaction_id: str, session: AsyncSession = Depends(get_session)):
    settings = get_settings()
    callback = f"{settings.APP_BASE_URL}/api/v1/payments/gateway/callback?transaction_id={transaction_id}&status=OK"
    return f"""
    <html><body style="font-family:sans-serif;text-align:center;padding:40px">
    <h2>Mock Payment Gateway</h2>
    <p>Transaction: {transaction_id}</p>
    <a href="{callback}" style="padding:12px 24px;background:#22c55e;color:white;text-decoration:none;border-radius:8px">
    Confirm Payment
    </a>
    </body></html>
    """


@router.get("/gateway/callback")
async def gateway_callback(
    transaction_id: str,
    status: str = "OK",
    session: AsyncSession = Depends(get_session),
):
    try:
        payment = await verify_gateway_payment(session, transaction_id, status)
        await session.commit()
        return {"status": "success", "payment_id": payment.id}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/{payment_id}/confirm", response_model=PaymentOut)
async def confirm(
    payment_id: str,
    session: AsyncSession = Depends(get_session),
    _: int = Depends(verify_admin),
):
    try:
        payment = await confirm_payment(session, payment_id)
        await session.commit()
        await session.refresh(payment)
        return payment
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
