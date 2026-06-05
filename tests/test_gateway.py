import pytest
from unittest.mock import AsyncMock, patch

from app.services.gateway import _generate_transaction_id


def test_transaction_id_unique():
    ids = {_generate_transaction_id() for _ in range(10)}
    assert len(ids) == 10


@pytest.mark.asyncio
async def test_initiate_gateway_payment():
    from app.services.gateway import initiate_gateway_payment
    from app.models.payment import Payment

    payment = Payment(id="p1", user_id="u1", stage_id="s1", amount=100000, method="pending", status="pending")
    session = AsyncMock()
    session.flush = AsyncMock()

    with patch("app.services.gateway.get_settings") as mock_settings:
        mock_settings.return_value.PAYMENT_GATEWAY_MODE = "mock"
        mock_settings.return_value.APP_BASE_URL = "http://localhost:8000"
        result = await initiate_gateway_payment(session, payment)

    assert result["transaction_id"]
    assert "gateway_url" in result
    assert payment.transaction_id == result["transaction_id"]
