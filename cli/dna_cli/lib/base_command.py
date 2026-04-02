#!/usr/bin/env python3
"""Base command helpers for the DNA CLI."""

from __future__ import annotations

import argparse
import sys
from abc import ABC, abstractmethod

from .auth import Credentials
from .command_context import CommandContext
from .environment import Environment


class BaseCommand(ABC):
    """Base class for all DNA CLI commands."""

    def __init__(self, context: CommandContext):
        self.environment = context.environment
        self.credentials = context.credentials
        self.settings = context.settings

    @abstractmethod
    def execute(self, args: list[str]) -> int:
        """Execute the command with given arguments."""

    @abstractmethod
    def show_usage(self) -> None:
        """Show usage information for this command."""

    def create_parser(
        self, prog: str, description: str, epilog: str | None = None
    ) -> argparse.ArgumentParser:
        return argparse.ArgumentParser(
            prog=prog,
            description=description,
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=epilog,
        )

    def error(self, message: str, exit_code: int = 1) -> None:
        print(f"Error: {message}", file=sys.stderr)
        sys.exit(exit_code)

    def require_environment(self) -> Environment:
        if not self.environment:
            self.error("Environment required but none is active")
            raise AssertionError("Should have raised SystemExit")
        return self.environment

    def require_credentials(self) -> Credentials:
        if not self.credentials:
            self.error("Authentication required but no credentials provided")
            raise AssertionError("Should have raised SystemExit")
        return self.credentials
