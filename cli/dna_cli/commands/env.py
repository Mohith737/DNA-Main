#!/usr/bin/env python3
"""DNA environment command."""

from __future__ import annotations

import sys

from dna_cli.lib.base_command import BaseCommand
from dna_cli.lib.command_context import CommandContext
from dna_cli.lib.config import (
    get_active_env,
    get_env_url,
    list_envs,
    set_active_env,
    set_env_url,
    validate_env,
)


class EnvCommand(BaseCommand):
    """Manage DNA environment configuration."""

    def __init__(self, context: CommandContext):
        super().__init__(context)

    def show_usage(self) -> None:
        print(
            """
DNA Env Command - Manage environment configuration

Usage:
  dna env activate <name>
  dna env show
  dna env list
  dna env set-url <name> <url>

Subcommands:
  activate <name>    Set active environment to name
  show               Show current active environment
  list               List all environments
  set-url <name>     Set base URL for environment (use for dev)

Examples:
  dna env activate local
  dna env activate dev
  dna env set-url dev https://your-cloud-run-url
  dna env show
  dna env list
            """.strip()
        )

    def execute(self, args: list[str]) -> int:
        if len(args) < 1:
            print("Error: env requires a subcommand", file=sys.stderr)
            self.show_usage()
            return 1

        subcommand = args[0]
        sub_args = args[1:]

        if subcommand in {"-h", "--help", "help"}:
            self.show_usage()
            return 0

        if subcommand == "activate":
            return self._handle_activate(sub_args)
        if subcommand == "show":
            return self._handle_show(sub_args)
        if subcommand == "list":
            return self._handle_list(sub_args)
        if subcommand == "set-url":
            return self._handle_set_url(sub_args)

        print(f"Error: '{subcommand}' is not a valid env subcommand", file=sys.stderr)
        self.show_usage()
        return 1

    def _handle_activate(self, args: list[str]) -> int:
        if len(args) != 1:
            print("Error: activate requires exactly one environment name", file=sys.stderr)
            print("Usage: dna env activate <name>", file=sys.stderr)
            return 1
        env_name = args[0]
        if not validate_env(env_name):
            print(f"Error: Invalid environment '{env_name}'", file=sys.stderr)
            print(f"Valid environments: {', '.join(list_envs())}")
            return 1
        try:
            set_active_env(env_name)
            print(f"Active environment set to: {env_name}")
            return 0
        except ValueError as exc:
            self.error(str(exc))
            return 1

    def _handle_show(self, args: list[str]) -> int:
        if args:
            print("Error: show does not accept arguments", file=sys.stderr)
            return 1
        active = get_active_env()
        if not active:
            print("No active environment set")
            print(f"Available environments: {', '.join(list_envs())}")
            print("Use 'dna env activate <name>' to set an environment")
            return 0
        url = get_env_url(active)
        print(f"Current active environment: {active}")
        if url:
            print(f"  Base URL: {url}")
        return 0

    def _handle_list(self, args: list[str]) -> int:
        if args:
            print("Error: list does not accept arguments", file=sys.stderr)
            return 1
        active = get_active_env()
        print("Available DNA environments:")
        for env_name in list_envs():
            marker = " (active)" if env_name == active else ""
            url = get_env_url(env_name)
            url_display = url or "(not set)"
            print(f"  {env_name}{marker} - {url_display}")
        return 0

    def _handle_set_url(self, args: list[str]) -> int:
        if len(args) != 2:
            print("Error: set-url requires <name> <url>", file=sys.stderr)
            print("Usage: dna env set-url <name> <url>", file=sys.stderr)
            return 1
        env_name, url = args
        if not validate_env(env_name):
            print(f"Error: Invalid environment '{env_name}'", file=sys.stderr)
            print(f"Valid environments: {', '.join(list_envs())}")
            return 1
        set_env_url(env_name, url)
        print(f"Set URL for {env_name}: {url}")
        return 0
