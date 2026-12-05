"""Typed, environment-driven application configuration."""

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Runtime configuration with explicit development/test/production profiles.

    Environment variables are the final override layer. The ``environment`` field
    selects the profile defaults, while explicit values always win.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    app_name: str = Field(default="Chezaport", min_length=1)
    app_version: str = "0.1.0"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./backbone.db"
    database_echo: bool = False
    database_pool_size: int = Field(default=5, ge=1)
    database_max_overflow: int = Field(default=10, ge=0)
    database_pool_pre_ping: bool = True
    log_level: str = "INFO"
    log_json: bool = False
    identity_observation_enabled: bool = False
    trust_cloudflare_proxy_headers: bool = False
    cors_origins: list[str] = Field(default_factory=list)
    jwt_secret_key: str | None = Field(default=None, min_length=32)
    access_token_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_days: int = Field(default=30, ge=1, le=365)
    football_data_api_token: str | None = None
    telegram_bot_token: str | None = Field(default=None, min_length=20)
    telegram_channel_id: str = "@ChezaPortMatchDesk"
    public_site_url: str = "https://chezaport-web.onrender.com"
    football_data_competition_codes: list[str] = Field(
        default_factory=lambda: [
            "PL",
            "CL",
            "PD",
            "BL1",
            "SA",
            "FL1",
            "DED",
            "PPL",
            "BSA",
            "ELC",
            "CLI",
        ]
    )
    sports_sync_enabled: bool = True
    sports_sync_interval_seconds: int = Field(default=900, ge=300, le=86_400)
    public_api_rate_limit_per_minute: int = Field(default=120, ge=1, le=10_000)
    match_report_rate_limit_per_minute: int = Field(default=10, ge=1, le=1_000)
    ads_enabled: bool = False
    affiliate_enabled: bool = False
    affiliate_program_name: str = "Jumia Affiliate Partner"
    affiliate_allowed_hosts: list[str] = Field(default_factory=list)
    affiliate_campaigns: dict[str, dict[str, str]] = Field(default_factory=dict)
    ads_provider: Literal["none", "adsense", "adsterra"] = "none"
    # Adsterra stays fail-closed until publisher-dashboard snippets are verified.
    adsterra_publisher_snippets_verified: bool = False
    adsterra_native_banner_key: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    ads_consent_platform_ready: bool = False
    adsense_publisher_id: str | None = Field(default=None, pattern=r"^ca-pub-[0-9]{16}$")
    adsense_slot_top_banner: str | None = Field(default=None, pattern=r"^[0-9]{8,16}$")
    adsense_slot_sidebar: str | None = Field(default=None, pattern=r"^[0-9]{8,16}$")
    adsense_slot_in_feed: str | None = Field(default=None, pattern=r"^[0-9]{8,16}$")
    adsense_slot_bottom_banner: str | None = Field(default=None, pattern=r"^[0-9]{8,16}$")
    cors_allow_credentials: bool = False
    cors_allow_methods: list[str] = Field(
        default_factory=lambda: [
            "GET",
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
            "OPTIONS",
        ]
    )
    cors_allow_headers: list[str] = Field(
        default_factory=lambda: [
            "Authorization",
            "Content-Type",
            "X-Request-ID",
            "X-Test-Run-ID",
            "X-Test-Profile",
        ]
    )

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_postgresql_url(cls, value: object) -> object:
        """Normalize managed-host PostgreSQL URLs for the asyncpg driver."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return value.replace("postgres://", "postgresql+asyncpg://", 1)
            if value.startswith("postgresql://"):
                return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        return value

    @model_validator(mode="after")
    def validate_profile(self) -> "Settings":
        if self.environment in (Environment.STAGING, Environment.PRODUCTION):
            profile = self.environment.value
            if self.debug:
                raise ValueError(f"debug must be false in {profile}")
            if not self.database_url.startswith("postgresql+asyncpg://"):
                raise ValueError(f"{profile} requires a PostgreSQL asyncpg DATABASE_URL")
            self.log_json = True
        if self.environment is Environment.TEST:
            self.debug = False
        return self

    @classmethod
    def for_profile(cls, profile: Environment | str) -> "Settings":
        """Build deterministic settings for tests, local development, or production."""
        environment = Environment(profile)
        if environment is Environment.TEST:
            return cls(
                environment=environment,
                database_url="sqlite+aiosqlite:///:memory:",
                log_json=False,
            )
        if environment in (Environment.STAGING, Environment.PRODUCTION):
            return cls(
                environment=environment,
                debug=False,
                database_url="postgresql+asyncpg://backbone:backbone@localhost:5432/backbone",
                log_json=True,
            )
        return cls(environment=environment)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings object."""
    return Settings()
