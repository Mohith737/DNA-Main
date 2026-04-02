#!/usr/bin/env python3
"""DNA authentication helpers (Bearer token based)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .config import get_active_env, list_envs, validate_env
from .environment import Environment

_USER_DATA_DIR = Path.home() / ".dna"


@dataclass(frozen=True)
class Credentials:
    access_token: str
    token_type: str
    tenant_id: str
    base_url: str
    expires_at: datetime


def _get_credentials_file(env_name: str) -> Path:
    return _USER_DATA_DIR / f"{env_name}.credentials.json"


def _load_credentials(env_name: str) -> Credentials | None:
    creds_file = _get_credentials_file(env_name)
    if not creds_file.exists():
        return None
    try:
        with open(creds_file) as handle:
            data = json.load(handle)
        expires_at = datetime.fromisoformat(data.get("expires_at", ""))
        if datetime.now(UTC) >= expires_at:
            return None
        return Credentials(
            access_token=data["access_token"],
            token_type=data.get("token_type", "Bearer"),
            tenant_id=data["tenant_id"],
            base_url=data["base_url"],
            expires_at=expires_at,
        )
    except (json.JSONDecodeError, KeyError, ValueError, OSError):
        return None


def _save_credentials(env_name: str, creds: Credentials) -> None:
    _USER_DATA_DIR.mkdir(exist_ok=True)
    data = {
        "base_url": creds.base_url,
        "access_token": creds.access_token,
        "token_type": creds.token_type,
        "tenant_id": creds.tenant_id,
        "created_at": datetime.now(UTC).isoformat(),
        "expires_at": creds.expires_at.isoformat(),
    }
    with open(_get_credentials_file(env_name), "w") as handle:
        json.dump(data, handle, indent=2)


def _delete_credentials(env_name: str) -> None:
    creds_file = _get_credentials_file(env_name)
    if creds_file.exists():
        creds_file.unlink()


async def get_credentials(env: Environment | None = None) -> Credentials:
    if env is None:
        env = Environment.from_active()
    creds = _load_credentials(env.name)
    if creds:
        return creds
    raise RuntimeError(
        "Not authenticated. Run 'dna auth impersonate <email>' "
        "or 'dna auth login --access-token <token> --tenant-id <tenant-id>'."
    )


async def get_credentials_for_env(env_name: str) -> Credentials:
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")
    env = Environment.from_name(env_name)
    return await get_credentials(env)


def clear_credentials(env_name: str | None = None) -> None:
    if env_name is None:
        env_name = get_active_env()
    if not env_name:
        raise RuntimeError("No active environment set")
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")
    _delete_credentials(env_name)


def store_credentials(env_name: str, creds: Credentials) -> None:
    _save_credentials(env_name, creds)


def get_auth_status(env_name: str | None = None) -> dict:
    if env_name is None:
        env_name = get_active_env()
        if not env_name:
            return {"status": "no_active_environment", "environment": None}
    if not validate_env(env_name):
        raise ValueError(f"Invalid environment: {env_name}. Valid: {', '.join(list_envs())}")

    creds = _load_credentials(env_name)
    if creds:
        now = datetime.now(UTC)
        is_expired = now >= creds.expires_at
        return {
            "status": "expired" if is_expired else "authenticated",
            "environment": env_name,
            "expires_at": creds.expires_at.isoformat(),
            "expired": is_expired,
        }
    return {"status": "not_authenticated", "environment": env_name}
