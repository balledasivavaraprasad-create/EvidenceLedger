from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application configuration loaded from environment or `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EvidenceLedger API"
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_debug: bool = False
    app_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongodb_db_name: str = "evidenceledger"
    mongodb_server_selection_timeout_ms: int = Field(default=3000, ge=500, le=30000)
    mongodb_connect_timeout_ms: int = Field(default=3000, ge=500, le=30000)
    mongodb_max_pool_size: int = Field(default=50, ge=1, le=200)
    mongodb_min_pool_size: int = Field(default=5, ge=0, le=50)

    artifact_storage_dir: Path = Path("./data/artifacts")
    max_artifact_bytes: int = Field(default=50 * 1024 * 1024, ge=1024, le=200 * 1024 * 1024)

    crossref_mailto: str | None = None
    openalex_api_key: str | None = None
    unpaywall_email: str | None = None
    arxiv_min_interval_sec: float = Field(default=3.0, ge=0.0, le=30.0)
    http_timeout_sec: float = Field(default=15.0, ge=1.0, le=120.0)

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"

    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_base_url: str = "https://cloud.langfuse.com"

    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-key-replace-in-prod-32chars",
        min_length=32,
    )
    jwt_access_ttl_minutes: int = Field(default=30, ge=5, le=120)
    jwt_refresh_ttl_days: int = Field(default=14, ge=1, le=60)
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    frontend_base_url: str = "http://localhost:5173"
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_uri: str = "http://localhost:5173/auth/oauth/callback"

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = "balledasivavaraprasad@gmail.com"
    smtp_password: str | None = None
    smtp_from_email: str = "balledasivavaraprasad@gmail.com"
    smtp_from_name: str = "EvidenceLedger"
    smtp_use_tls: bool = True

    @field_validator("mongodb_db_name")
    @classmethod
    def validate_db_name(cls, value: str) -> str:
        """Reject blank MongoDB database names."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("mongodb_db_name must not be blank")
        return cleaned

    @field_validator("app_cors_origins")
    @classmethod
    def validate_cors_origins(cls, origins: list[str]) -> list[str]:
        """Disallow wildcard CORS origins across environments."""
        for origin in origins:
            if origin.strip() == "*":
                raise ValueError("Wildcard '*' CORS origin is not allowed")
        return origins

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Require explicit non-default JWT secret outside local dev/test."""
        if self.app_env in ("staging", "production") and (
            self.jwt_secret_key.startswith("dev-only-insecure")
            or len(self.jwt_secret_key) < 32
        ):
            raise ValueError("Production/staging requires an explicit >=32 char jwt_secret_key")
        return self


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
