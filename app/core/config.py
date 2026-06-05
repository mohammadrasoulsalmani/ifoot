from pydantic import field_validator
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/football_predict"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "change-me-in-production"

    TELEGRAM_BOT_TOKEN: str = ""
    BALE_BOT_TOKEN: str = ""
    BALE_BOT_URL: str = "https://tapi.bale.ai"

    ADMIN_IDS: list[int] = []

    PLATFORM_FEE_PERCENT: int = 10
    REFERRAL_COMMISSION_PERCENT: int = 3
    PRIZE_PERCENT: int = 90

    APP_BASE_URL: str = "http://localhost:8000"
    PAYMENT_GATEWAY_MODE: str = "mock"
    NOTIFY_MINUTES_BEFORE: int = 60
    ENABLE_SCHEDULER: bool = True
    USER_TOKEN_EXPIRE_MINUTES: int = 120
    RATE_LIMIT_PER_MINUTE: int = 60
    ADMIN_TOKEN_EXPIRE_HOURS: int = 8

    SOLANA_RPC_URL: str = "https://api.devnet.solana.com"
    SOLANA_PROGRAM_ID: str = "Foot1111111111111111111111111111111111111"
    SOLANA_TREASURY_PUBKEY: str = ""
    SOLANA_ORACLE_SECRET: str = ""

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            if not v.strip():
                return []
            return [int(x.strip()) for x in v.split(",") if x.strip()]
        return v

    @field_validator("ENABLE_SCHEDULER", mode="before")
    @classmethod
    def parse_bool(cls, v):
        if isinstance(v, str):
            return v.lower() in ("1", "true", "yes")
        return v

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
