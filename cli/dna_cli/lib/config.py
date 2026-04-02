#!/usr/bin/env python3
"""DNA CLI configuration management."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

VALID_ENVS = ["local", "dev"]
_DEFAULT_URLS: dict[str, str | None] = {
    "local": "http://localhost:5173",
    "dev": None,
}

_USER_DATA_DIR = Path.home() / ".dna"
_CONFIG_FILE = _USER_DATA_DIR / "config.json"


@dataclass
class EnvironmentConfig:
    active_env: str | None = None
    env_urls: dict[str, str | None] = field(default_factory=dict)


def _ensure_user_data_dir() -> None:
    _USER_DATA_DIR.mkdir(exist_ok=True)


def _load_config() -> EnvironmentConfig:
    if not _CONFIG_FILE.exists():
        return EnvironmentConfig(env_urls=_DEFAULT_URLS.copy())
    try:
        with open(_CONFIG_FILE) as handle:
            data = json.load(handle)
        env_urls = _DEFAULT_URLS.copy()
        env_urls.update(data.get("env_urls", {}))
        return EnvironmentConfig(
            active_env=data.get("active_env"),
            env_urls=env_urls,
        )
    except (json.JSONDecodeError, OSError, KeyError, TypeError):
        return EnvironmentConfig(env_urls=_DEFAULT_URLS.copy())


def _save_config(config: EnvironmentConfig) -> None:
    _ensure_user_data_dir()
    data = {
        "active_env": config.active_env,
        "env_urls": config.env_urls,
    }
    with open(_CONFIG_FILE, "w") as handle:
        json.dump(data, handle, indent=2)


def validate_env(env: str) -> bool:
    return env in VALID_ENVS


def get_active_env() -> str | None:
    return _load_config().active_env


def set_active_env(env: str) -> None:
    if not validate_env(env):
        raise ValueError(f"Invalid environment: {env}. Valid: {', '.join(VALID_ENVS)}")
    config = _load_config()
    config.active_env = env
    _save_config(config)


def get_env_url(env: str) -> str | None:
    if not validate_env(env):
        raise ValueError(f"Invalid environment: {env}. Valid: {', '.join(VALID_ENVS)}")
    config = _load_config()
    return config.env_urls.get(env) or _DEFAULT_URLS.get(env)


def set_env_url(env: str, url: str) -> None:
    if not validate_env(env):
        raise ValueError(f"Invalid environment: {env}. Valid: {', '.join(VALID_ENVS)}")
    config = _load_config()
    config.env_urls[env] = url
    _save_config(config)


def list_envs() -> list[str]:
    return VALID_ENVS.copy()
