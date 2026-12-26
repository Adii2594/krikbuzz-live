from functools import lru_cache
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "Krikbuzz Live"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"
    )

    # JWT
    JWT_SECRET_KEY: str = "krikbuzz-dev-secret-change-in-production-min-32-chars!"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    # Database (PostgreSQL default for production)
    DATABASE_URL: str = (
        "postgresql+psycopg://krikbuzz:krikbuzz@localhost:5432/krikbuzz_live"
    )

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_ALLOW_FALLBACK: bool = False

    # Simulator
    SIMULATOR_AUTO_START: bool = False
    SIMULATOR_INTERVAL_SECONDS: float = 2.5
    DEMO_MATCH_ID: str = "demo"

    # AI Provider
    AI_PROVIDER: str = "gemini"  # gemini | openai | mock
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    AI_TIMEOUT_SECONDS: float = 8.0

    # Rate limits
    CHAT_RATE_LIMIT_MAX: int = 5
    CHAT_RATE_LIMIT_WINDOW_SECONDS: int = 10
    CHAT_MAX_LENGTH: int = 500

    # Seed Admin
    SEED_ADMIN_NAME: str = "Admin User"
    SEED_ADMIN_EMAIL: str = "admin@krikbuzz.live"
    SEED_ADMIN_PASSWORD: str = ""  # no admin is seeded without one

    @property
    def cors_origins_list(self) -> List[str]:
        if not self.CORS_ORIGINS:
            return []
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @field_validator("SIMULATOR_INTERVAL_SECONDS")
    @classmethod
    def validate_interval(cls, v: float) -> float:
        return max(0.1, float(v))


@lru_cache
def get_settings() -> Settings:
    loaded = Settings()
    if loaded.ENVIRONMENT == "production" and (
        "dev-secret" in loaded.JWT_SECRET_KEY or "replace-with" in loaded.JWT_SECRET_KEY
    ):
        raise RuntimeError("Set a strong JWT_SECRET_KEY before running in production")
    return loaded


settings = get_settings()
