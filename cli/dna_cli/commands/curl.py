#!/usr/bin/env python3
"""DNA curl command."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import sys
from urllib.parse import urlparse

from dna_cli.lib.auth import Credentials, get_credentials
from dna_cli.lib.base_command import BaseCommand
from dna_cli.lib.environment import Environment

class CurlCommand(BaseCommand):
    """Enhanced curl wrapper with DNA authentication."""

    def show_usage(self) -> None:
        print(
            """
DNA Curl Command - Enhanced curl with automatic authentication

Usage: dna curl [curl options] <url or path>

This wraps curl and automatically injects Bearer token auth headers
for the active DNA environment.

Examples:
  dna curl /api/v1/clients
  dna curl -X POST -d '{"name": "Acme"}' /api/v1/clients
  dna curl https://your-dev-url/api/v1/projects
            """.strip()
        )

    def execute(self, args: list[str]) -> int:
        if not args:
            print("curl: try 'curl --help' for more information", file=sys.stderr)
            return 2

        if not shutil.which("curl"):
            print("curl: command not found", file=sys.stderr)
            return 127

        try:
            return asyncio.run(self._curl_with_auth(args))
        except KeyboardInterrupt:
            return 130

    async def _curl_with_auth(self, args: list[str]) -> int:
        url_index, url_value = self._find_url_arg(args)
        if url_index is None or url_value is None:
            result = subprocess.run(["curl"] + args)
            return result.returncode

        env = self.environment
        target_url = url_value
        needs_auth = False

        if url_value.startswith("/"):
            env = env or Environment.from_active()
            target_url = f"{env.base_url}{url_value}"
            needs_auth = True
        else:
            env = env or Environment.from_active()
            if self._is_env_url(env, url_value):
                needs_auth = True

        final_args = list(args)
        final_args[url_index] = target_url

        if not needs_auth:
            result = subprocess.run(["curl"] + final_args)
            return result.returncode

        try:
            creds = self.credentials or await get_credentials(env)
            curl_args = self._get_curl_auth_args(creds, target_url)
            result = subprocess.run(["curl"] + curl_args + final_args)
            return result.returncode
        except Exception as exc:
            print(
                f"curl: (7) Failed to connect to authentication server ({exc})",
                file=sys.stderr,
            )
            return 7

    def _find_url_arg(self, args: list[str]) -> tuple[int | None, str | None]:
        for index, arg in enumerate(args):
            if arg.startswith(("http://", "https://")):
                return index, arg
            if arg.startswith("/"):
                return index, arg
        return None, None

    def _is_env_url(self, env: Environment, url: str) -> bool:
        try:
            env_parsed = urlparse(env.base_url)
            url_parsed = urlparse(url)
            return env_parsed.hostname == url_parsed.hostname
        except Exception:
            return False

    def _get_curl_auth_args(self, creds: Credentials, url: str) -> list[str]:
        _ = url
        return [
            "-H",
            f"Authorization: {creds.token_type} {creds.access_token}",
            "-H",
            f"X-Tenant-Id: {creds.tenant_id}",
        ]
