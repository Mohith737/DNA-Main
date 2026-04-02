from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class AdminJwtKey(BaseModel):
    kid: str
    key: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    database_url: str | None = None
    google_client_id: str | None = None
    google_client_secret: str | None = None
    google_redirect_url: str | None = None
    base_url: str | None = None

    @property
    def resolved_base_url(self) -> str:
        if self.base_url:
            return self.base_url
        import logging

        logging.getLogger(__name__).warning(
            "BASE_URL not set; defaulting to http://localhost:5173. "
            "Set BASE_URL to your public domain in production."
        )
        return "http://localhost:5173"

    post_login_redirect: str | None = None
    post_logout_redirect: str | None = None
    allow_impersonate: bool = False
    admin_jwt_public_keys: Annotated[list[AdminJwtKey], NoDecode] = []
    api_jwt_public_keys: Annotated[list[AdminJwtKey], NoDecode] = []
    api_jwt_jwks_url: str | None = None
    api_jwt_jwks_timeout_seconds: float = 2.0
    api_jwt_jwks_retry_attempts: int = 2
    api_jwt_jwks_cache_ttl_seconds: int = 300
    api_jwt_private_key: str | None = None
    api_jwt_private_key_b64: str | None = None
    api_jwt_private_key_kid: str | None = None
    api_jwt_ttl_seconds: int = 3600
    test_user_domain: str = "dna.example.com"

    @field_validator("admin_jwt_public_keys", mode="before")
    @classmethod
    def parse_admin_jwt_public_keys(cls, value: object) -> object:
        return cls._parse_jwt_keys(value)

    @field_validator("api_jwt_public_keys", mode="before")
    @classmethod
    def parse_api_jwt_public_keys(cls, value: object) -> object:
        return cls._parse_jwt_keys(value)

    @classmethod
    def _parse_jwt_keys(cls, value: object) -> object:
        if value is None or value == "":
            return []
        if isinstance(value, list):
            return value
        if not isinstance(value, str):
            return value

        raw = value.strip()
        if not raw:
            return []

        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            # Backward-compatibility for malformed values like:
            # [{kid:abc,key:base64...},{kid:def,key:base64...}]
            items: list[dict[str, str]] = []
            for body in re.findall(r"\{([^{}]+)\}", raw):
                entry: dict[str, str] = {}
                for pair in body.split(","):
                    if ":" not in pair:
                        continue
                    key, val = pair.split(":", 1)
                    entry[key.strip()] = val.strip()
                if "kid" in entry and "key" in entry:
                    items.append({"kid": entry["kid"], "key": entry["key"]})
            if items:
                return items
            raise

    # Frontend SPA distribution (when bundled with the API)
    # If unset, defaults to "app/frontend-dist" next to this file
    frontend_dist_path: str | None = None

    # Security Headers
    enable_security_headers: bool = True

    # Database Connection Pool Settings
    # Recommended values vary by database and deployment:
    # - SQLite: No pool (uses NullPool automatically)
    # - PostgreSQL Dev: pool_size=5, max_overflow=10
    # - PostgreSQL Prod: pool_size=20, max_overflow=40
    # - MySQL: Same as PostgreSQL, but consider pool_recycle=3600
    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_pool_pre_ping: bool = True
    db_pool_recycle: int = 3600  # 1 hour in seconds
    db_echo: bool = False

    temporal_enabled: bool = False
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "timesheets"
    temporal_relay_poll_interval_seconds: float = 2.0
    temporal_submission_reminder_delay_seconds: int = 300
    notifications_relay_enabled: bool = True
    notifications_relay_poll_interval_seconds: float = 2.0
    notifications_dispatcher: Literal["logging", "http"] = "logging"
    notifications_http_base_url: str | None = None
    notifications_http_timeout_seconds: float = 2.0

    @property
    def effective_db_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.env == "test":
            return "sqlite+aiosqlite:///./test.db"
        return "sqlite+aiosqlite:///./local.db"

    @property
    def resolved_frontend_dist(self) -> Path | None:
        """
        Returns the SPA dist directory if present.

        In production Docker builds, we set FRONTEND_DIST_PATH to the copied
        Vite build output. Locally, developers can point this to their
        `client/dist` if they run `npm run build`.
        """

        if self.frontend_dist_path:
            candidate = Path(self.frontend_dist_path).expanduser().resolve()
            if candidate.exists():
                return candidate
        default = Path(__file__).resolve().parent.parent / "frontend-dist"
        return default if default.exists() else None


@lru_cache
def get_settings() -> Settings:
    return Settings()
