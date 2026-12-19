"""Application settings, read from environment variables (and an optional .env file)."""
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_SECRET = "change-me-in-env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    database_url: str = "mysql+pymysql://root:password@localhost:3306/teachback?charset=utf8mb4"

    jwt_secret: str = _PLACEHOLDER_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    anthropic_api_key: str = ""
    llm_model: str = "claude-haiku-5-5"
    llm_timeout_seconds: float = 60.0
    llm_max_tokens: int = 4096

    upload_dir: str = "uploads"
    max_upload_mb: int = 50

    community_min_students: int = 3  # smallest group, term or course the community view will ever show

    extraction_window_chars: int = 6000
    extraction_max_windows: int = 20

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @model_validator(mode="after")
    def _reject_placeholder_secret_in_production(self) -> "Settings":
        if self.app_env == "production" and self.jwt_secret == _PLACEHOLDER_SECRET:
            raise ValueError("JWT_SECRET must be set when APP_ENV=production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
