from app.core.security import create_user_token, decode_user_token


def test_create_and_decode_token():
    token = create_user_token("user-123", "live", "stage-456", expires_minutes=60)
    payload = decode_user_token(token)
    assert payload["sub"] == "user-123"
    assert payload["scope"] == "live"
    assert payload["stage_id"] == "stage-456"


def test_invalid_scope_raises():
    import pytest
    with pytest.raises(ValueError):
        create_user_token("u1", "invalid")
