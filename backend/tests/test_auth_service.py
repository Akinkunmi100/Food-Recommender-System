"""Focused regression tests for authentication configuration."""

from app.core.config import Settings
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
)


def test_development_jwt_secret_is_stable():
    settings = Settings(
        APP_ENV="development",
        JWT_SECRET_KEY="",
        _env_file=None,
    )

    assert settings.jwt_secret
    assert settings.jwt_secret == settings.jwt_secret


def test_access_token_round_trip():
    token = create_access_token({"sub": "test-user-id"})

    assert decode_access_token(token)["sub"] == "test-user-id"


def test_refresh_token_cannot_be_used_as_access_token():
    token = create_refresh_token({"sub": "test-user-id"})

    assert decode_access_token(token) is None
    assert decode_access_token(token, expected_type="refresh")["sub"] == "test-user-id"
