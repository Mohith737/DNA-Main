#!/usr/bin/env python3
"""Environment configuration for DNA CLI."""

from __future__ import annotations

from dataclasses import dataclass

from .config import get_active_env, get_env_url, list_envs, validate_env


@dataclass(frozen=True)
class Environment:
    name: str
    base_url: str

    @classmethod
    def from_name(cls, name: str) -> Environment:
        if not validate_env(name):
            raise ValueError(f"Invalid environment: {name}. Valid: {', '.join(list_envs())}")
        base_url = get_env_url(name)
        if not base_url:
            raise RuntimeError(
                f"No URL configured for environment '{name}'. "
                f"Set one with: dna env set-url {name} https://..."
            )
        return cls(name=name, base_url=base_url.rstrip("/"))

    @classmethod
    def from_active(cls) -> Environment:
        active = get_active_env()
        if not active:
            raise RuntimeError(
                "No active environment set. Use 'dna env activate <name>' to set one."
            )
        return cls.from_name(active)

    @property
    def is_local(self) -> bool:
        return self.name == "local"

    def __str__(self) -> str:
        return f"{self.name} ({self.base_url})"
