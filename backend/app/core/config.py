"""Application configuration using pydantic-settings."""

import secrets
from pydantic import PrivateAttr
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Global application settings loaded from environment variables."""

    _resolved_jwt_secret: str = PrivateAttr(default="")

    # App
    APP_NAME: str = "NaijaFood AI"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/naijafood_db"
    DATABASE_URL_SYNC: str = "postgresql://postgres:password@localhost:5432/naijafood_db"

    # Auth
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # LLM
    OPENAI_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    HUGGINGFACE_API_KEY: str = ""
    LLM_PROVIDER_CHAIN: str = "gemini,openai,ollama,huggingface"
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"

    # Twilio/WhatsApp
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_NUMBER: str = ""

    # Payments
    PAYSTACK_SECRET_KEY: str = ""
    STRIPE_SECRET_KEY: str = ""

    # Monitoring
    SENTRY_DSN: str = ""

    # Rate Limiting
    RATE_LIMIT_DEFAULT: str = "60/minute"
    RATE_LIMIT_AI: str = "10/minute"

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def jwt_secret(self) -> str:
        """Return the stable JWT secret resolved when settings were created."""
        return self._resolved_jwt_secret

    def model_post_init(self, __context) -> None:
        """Resolve the JWT secret once so tokens remain valid for this process."""
        if self.JWT_SECRET_KEY and self.JWT_SECRET_KEY != "CHANGE_ME_generate_with_openssl_rand_hex_32":
            self._resolved_jwt_secret = self.JWT_SECRET_KEY
        elif self.APP_ENV == "production":
            raise ValueError(
                "JWT_SECRET_KEY must be explicitly set in production! "
                "Generate one with: openssl rand -hex 32"
            )
        else:
            # Development fallback remains stable until the process restarts.
            self._resolved_jwt_secret = secrets.token_hex(32)

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
