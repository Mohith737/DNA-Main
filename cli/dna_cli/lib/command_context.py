#!/usr/bin/env python3
"""Command context for DNA CLI commands."""

from __future__ import annotations

from dataclasses import dataclass

from .auth import Credentials
from .environment import Environment


@dataclass
class Settings:
    """Settings shared across CLI commands."""


@dataclass
class CommandContext:
    """Unified context object for all commands."""

    environment: Environment | None
    credentials: Credentials | None
    settings: Settings | None

    def __init__(
        self,
        environment: Environment | None = None,
        credentials: Credentials | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.environment = environment
        self.credentials = credentials
        self.settings = settings
