"""Payment gateway integration (mock + webhook verification)."""

import secrets
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models.payment import Payment
from app.services.payment import confirm_payment


def _generate_transaction_id() -> str:
    return secrets.token_hex(16).upper()


async def initiate_gateway_payment(
    session: AsyncSession, payment: Payment, gateway: str = "zarinpal"
) -> dict:
    settings = get_settings()
    tx_id = _generate_transaction_id()
    payment.gateway = gateway
    payment.transaction_id = tx_id
    payment.method = "gateway"

    if settings.PAYMENT_GATEWAY_MODE == "mock":
        base = settings.APP_BASE_URL.rstrip("/")
        payment.gateway_url = f"{base}/api/v1/payments/gateway/mock/{tx_id}"
    else:
        payment.gateway_url = f"https://sandbox.zarinpal.com/pg/StartPay/{tx_id}"

    await session.flush()
    return {
        "payment_id": payment.id,
        "transaction_id": tx_id,
        "amount": float(payment.amount),
        "gateway_url": payment.gateway_url,
        "gateway": gateway,
    }


async def verify_gateway_payment(
    session: AsyncSession, transaction_id: str, status: str = "OK"
) -> Payment:
    from sqlalchemy import select

    result = await session.execute(
        select(Payment).where(Payment.transaction_id == transaction_id)
    )
    payment = result.scalar_one_or_none()
    if not payment:
        raise ValueError("Payment transaction not found")
    if payment.status == "confirmed":
        return payment
    if status.upper() != "OK":
        payment.status = "failed"
        await session.flush()
        raise ValueError("Payment verification failed")

    payment.verified_at = datetime.utcnow()
    payment.receipt_note = f"gateway:{transaction_id}"
    return await confirm_payment(session, payment.id)


async def submit_manual_receipt(
    session: AsyncSession, payment_id: str, receipt_note: str
) -> Payment:
    payment = await session.get(Payment, payment_id)
    if not payment:
        raise ValueError("Payment not found")
    if payment.status != "pending":
        raise ValueError("Payment is not pending")
    payment.receipt_note = receipt_note
    await session.flush()
    return payment
