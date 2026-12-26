"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Twiggy Genie"
    APP_ENV: str = "development"
    DEBUG: bool = False

    DATABASE_URL: str = "sqlite:///./twiggy_genie.db"
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    TOKEN_PEPPER: str = "twiggy-genie-dev-pepper-change-in-production"
    ORDER_CONFIRMATION_TTL_MINUTES: int = 10
    HIGH_VALUE_ORDER_THRESHOLD: float = 2000.0

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    MCP_SERVER_URL: str = "http://127.0.0.1:8000/mcp"
    MCP_PATH: str = "/mcp"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
