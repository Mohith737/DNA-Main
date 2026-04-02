#!/usr/bin/env python3
"""DNA auth command."""

from __future__ import annotations

import base64
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dna_cli.lib.admin_jwt import create_key_pair, load_private_key, make_admin_jwt
from dna_cli.lib.auth import Credentials, clear_credentials, get_auth_status, store_credentials
from dna_cli.lib.base_command import BaseCommand
from dna_cli.lib.command_context import CommandContext
from dna_cli.lib.config import get_active_env, list_envs, validate_env
from dna_cli.lib.environment import Environment


class AuthCommand(BaseCommand):
    """Manage DNA authentication."""

    def __init__(self, context: CommandContext):
        super().__init__(context)

    def show_usage(self) -> None:
        print(
            """
DNA Auth Command - Manage authentication

Usage: dna auth <subcommand> [arguments]

Subcommands:
  login              Store JWT credentials for DNA environment
  logout             Logout from DNA environment
  status             Show authentication status
  create-key-pair    Generate admin JWT key pair and update server/.env
  impersonate        Impersonate a test user (admin JWT)
  create-user        Create a test user (admin JWT)

Arguments:
  login args:
    [environment] --access-token <token> --tenant-id <tenant-id> [--expires-in <seconds>]

Examples:
  dna auth login --access-token <token> --tenant-id tenant-test
  dna auth login dev --access-token <token> --tenant-id tenant-test
  dna auth logout            Logout from active environment
  dna auth status            Show auth status for active environment
  dna auth create-key-pair
  dna auth impersonate intern@dna.example.com "Intern User"
  dna auth create-user intern@dna.example.com "Intern User"

Available environments:
  local     http://localhost:5173
  dev       Cloud Run (set via 'dna env set-url dev https://...')
            """.strip()
        )

    def execute(self, args: list[str]) -> int:
        if not args:
            self.show_usage()
            return 1

        subcommand = args[0]

        if subcommand == "login":
            return self._login(args[1:])

        env_name = args[1] if len(args) > 1 else None
        if subcommand == "logout":
            return self._logout(env_name)
        if subcommand == "status":
            return self._status(env_name)
        if subcommand == "create-key-pair":
            return self._create_key_pair(args[1:])
        if subcommand == "impersonate":
            return self._impersonate(args[1:])
        if subcommand == "create-user":
            return self._create_user(args[1:])

        print(f"Error: Unknown subcommand '{subcommand}'", file=sys.stderr)
        self.show_usage()
        return 1

    def _parse_login_args(self, args: list[str]) -> tuple[str | None, str | None, str | None, int]:
        env_name: str | None = None
        access_token: str | None = None
        tenant_id: str | None = None
        expires_in = 3600

        i = 0
        if i < len(args) and not args[i].startswith("--"):
            env_name = args[i]
            i += 1

        while i < len(args):
            flag = args[i]
            i += 1
            if flag == "--access-token":
                if i >= len(args):
                    raise ValueError("Missing value for --access-token")
                access_token = args[i]
            elif flag == "--tenant-id":
                if i >= len(args):
                    raise ValueError("Missing value for --tenant-id")
                tenant_id = args[i]
            elif flag == "--expires-in":
                if i >= len(args):
                    raise ValueError("Missing value for --expires-in")
                try:
                    expires_in = int(args[i])
                except ValueError as exc:
                    raise ValueError("--expires-in must be an integer") from exc
                if expires_in <= 0:
                    raise ValueError("--expires-in must be greater than zero")
            else:
                raise ValueError(f"Unknown login argument: {flag}")
            i += 1

        return env_name, access_token, tenant_id, expires_in

    def _login(self, args: list[str]) -> int:
        try:
            env_name, access_token, tenant_id, expires_in = self._parse_login_args(args)
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            print(
                "Usage: dna auth login [environment] --access-token <token> "
                "--tenant-id <tenant-id> [--expires-in <seconds>]",
                file=sys.stderr,
            )
            return 1

        if env_name:
            if not validate_env(env_name):
                print(f"Error: Invalid environment '{env_name}'", file=sys.stderr)
                print(f"Valid environments: {', '.join(list_envs())}")
                return 1
            target = env_name
        else:
            target = get_active_env()
            if not target:
                print("Error: No active environment set", file=sys.stderr)
                print("Use 'dna env activate <name>' to set an environment")
                return 1

        if not access_token or not tenant_id:
            print("Error: JWT mode requires explicit token input.", file=sys.stderr)
            print(
                "Use: dna auth login [environment] --access-token <token> "
                "--tenant-id <tenant-id> [--expires-in <seconds>]",
                file=sys.stderr,
            )
            print(
                "For local dev, create and store a token with: "
                "dna auth impersonate <email> [full_name]",
                file=sys.stderr,
            )
            return 1

        env = Environment.from_name(target)
        creds = Credentials(
            access_token=access_token,
            token_type="Bearer",
            tenant_id=tenant_id,
            base_url=env.base_url,
            expires_at=datetime.now(UTC) + timedelta(seconds=expires_in),
        )
        try:
            store_credentials(env.name, creds)
        except Exception as exc:
            print(f"Error: Failed to store credentials: {exc}", file=sys.stderr)
            return 1

        print(f"✓ Stored token credentials for {env.name}")
        print(f"  Token expires: {creds.expires_at.isoformat()}")
        return 0
    def _logout(self, env_name: str | None) -> int:
        if env_name:
            if not validate_env(env_name):
                print(f"Error: Invalid environment '{env_name}'", file=sys.stderr)
                print(f"Valid environments: {', '.join(list_envs())}")
                return 1
            target = env_name
        else:
            target = get_active_env()
            if not target:
                print("Error: No active environment set", file=sys.stderr)
                print("Use 'dna env activate <name>' to set an environment")
                return 1

        try:
            clear_credentials(target)
            print(f"✓ Logged out from {target}")
            print("  Local credentials have been cleared")
            return 0
        except Exception as exc:
            print(f"✗ Logout failed: {exc}", file=sys.stderr)
            return 1

    def _status(self, env_name: str | None) -> int:
        if env_name:
            if not validate_env(env_name):
                print(f"Error: Invalid environment '{env_name}'", file=sys.stderr)
                print(f"Valid environments: {', '.join(list_envs())}")
                return 1
            status = get_auth_status(env_name)
            print(f"Authentication status for {env_name}:")
        else:
            active = get_active_env()
            if active:
                print(f"Active environment: {active}")
                status = get_auth_status(active)
                print(f"Authentication status for {active}:")
            else:
                print("No active environment set")
                print("Use 'dna env activate <name>' to set an environment")
                return 0

        if status["status"] == "authenticated":
            print("  ✓ Authenticated")
            print(f"  Expires: {status['expires_at']}")
        elif status["status"] == "expired":
            print("  ✗ Expired (was authenticated)")
            print(f"  Expired at: {status['expires_at']}")
        elif status["status"] == "not_authenticated":
            print("  ✗ Not authenticated")
        elif status["status"] == "no_active_environment":
            print("  ✗ No active environment set")
        return 0

    def _create_key_pair(self, args: list[str]) -> int:
        kid = None
        if args:
            if len(args) == 2 and args[0] == "--kid":
                kid = args[1]
            else:
                print("Usage: dna auth create-key-pair [--kid <kid>]", file=sys.stderr)
                return 1

        try:
            key_pair = create_key_pair(kid)
        except Exception as exc:
            print(f"Error: Failed to create key pair: {exc}", file=sys.stderr)
            return 1

        try:
            env_path = self._server_env_path()
            self._append_public_key(env_path, key_pair.kid, key_pair.public_key_b64)
            self._configure_api_token_issuer(
                env_path, key_pair.kid, key_pair.private_key_path, key_pair.public_key_b64
            )
            env_msg = f"Updated {env_path}"
        except Exception as exc:
            env_msg = f"Warning: failed to update server/.env: {exc}"

        print("Created admin JWT key pair")
        print(f"  kid: {key_pair.kid}")
        print(f"  private key: {key_pair.private_key_path}")
        print(f"  public key (base64): {key_pair.public_key_b64}")
        print(f"  {env_msg}")
        return 0

    def _impersonate(self, args: list[str]) -> int:
        if len(args) < 1:
            print("Usage: dna auth impersonate <email> [full_name] [--kid <kid>]", file=sys.stderr)
            return 1

        email = args[0]
        full_name = None
        kid = None

        remaining = args[1:]
        if remaining and not remaining[0].startswith("--"):
            full_name = remaining[0]
            remaining = remaining[1:]

        if remaining:
            if len(remaining) == 2 and remaining[0] == "--kid":
                kid = remaining[1]
            else:
                print(
                    "Usage: dna auth impersonate <email> [full_name] [--kid <kid>]", file=sys.stderr
                )
                return 1

        env = self._require_active_env()
        try:
            kid, private_key = load_private_key(kid)
            token = make_admin_jwt(private_key, kid)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        payload = {"email": email, "full_name": full_name}
        ok, data, error = self._request_json(
            "POST", env, "/api/admin/impersonate", payload, token
        )
        if not ok:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        if not isinstance(data, dict):
            print("Error: Unexpected response from impersonate endpoint", file=sys.stderr)
            return 1

        access_token = data.get("access_token")
        token_type = data.get("token_type")
        tenant_id = data.get("tenant_id")
        expires_in = data.get("expires_in")
        if not isinstance(access_token, str) or not access_token:
            print("Error: Missing access token in response", file=sys.stderr)
            return 1
        if not isinstance(token_type, str) or not token_type:
            print("Error: Missing token_type in response", file=sys.stderr)
            return 1
        if not isinstance(tenant_id, str) or not tenant_id:
            print("Error: Missing tenant_id in response", file=sys.stderr)
            return 1

        ttl_seconds = int(expires_in) if isinstance(expires_in, int | float) else 3600
        expires_at = datetime.now(UTC) + timedelta(seconds=ttl_seconds)
        creds = Credentials(
            access_token=access_token,
            token_type=token_type,
            tenant_id=tenant_id,
            base_url=env.base_url,
            expires_at=expires_at,
        )
        try:
            store_credentials(env.name, creds)
        except Exception as exc:
            print(f"Error: Failed to store credentials: {exc}", file=sys.stderr)
            return 1

        print(f"✓ Impersonated {email} on {env.name}")
        print(f"  Token expires: {creds.expires_at.isoformat()}")
        return 0

    def _create_user(self, args: list[str]) -> int:
        if len(args) < 1:
            print("Usage: dna auth create-user <email> [full_name] [--kid <kid>]", file=sys.stderr)
            return 1

        email = args[0]
        full_name = None
        kid = None

        remaining = args[1:]
        if remaining and not remaining[0].startswith("--"):
            full_name = remaining[0]
            remaining = remaining[1:]

        if remaining:
            if len(remaining) == 2 and remaining[0] == "--kid":
                kid = remaining[1]
            else:
                print(
                    "Usage: dna auth create-user <email> [full_name] [--kid <kid>]", file=sys.stderr
                )
                return 1

        env = self._require_active_env()
        try:
            kid, private_key = load_private_key(kid)
            token = make_admin_jwt(private_key, kid)
        except Exception as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        payload = {"email": email, "full_name": full_name}
        ok, data, error = self._request_json("POST", env, "/api/admin/users", payload, token)
        if not ok:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        if not isinstance(data, dict):
            print("Error: Unexpected response from create-user endpoint", file=sys.stderr)
            return 1
        print(f"✓ Created user {data.get('email')} (id={data.get('id')})")
        return 0

    def _require_active_env(self) -> Environment:
        if self.environment:
            return self.environment
        active = get_active_env()
        if not active:
            print("Error: No active environment set", file=sys.stderr)
            print("Use 'dna env activate <name>' to set an environment", file=sys.stderr)
            raise SystemExit(1)
        return Environment.from_name(active)

    def _request_json(
        self,
        method: str,
        env: Environment,
        path: str,
        payload: dict,
        token: str,
    ) -> tuple[bool, object | None, str | None]:
        url = f"{env.base_url}{path}"
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        req = Request(url, data=data, method=method, headers=headers)
        try:
            with urlopen(req) as resp:
                body = resp.read()
                parsed = json.loads(body.decode("utf-8")) if body else None
                return True, parsed, None
        except HTTPError as exc:
            body = exc.read().decode("utf-8")
            return False, None, self._format_http_error(exc, body)
        except URLError as exc:
            return False, None, f"Failed to connect to {url}: {exc}"

    def _format_http_error(self, exc: HTTPError, body: str) -> str:
        if exc.code == 404:
            return "Endpoint not available (is ALLOW_IMPERSONATE=true?)"
        try:
            data = json.loads(body)
            error = data.get("error")
            if isinstance(error, dict):
                return error.get("message") or body
        except json.JSONDecodeError:
            pass
        return body or f"HTTP {exc.code}"

    def _server_env_path(self) -> Path:
        # repo_root/cli/dna_cli/commands/auth.py -> repo_root
        return Path(__file__).resolve().parents[3] / "server" / ".env"

    def _append_public_key(self, env_path: Path, kid: str, public_key_b64: str) -> None:
        entries = []
        prefix = ""
        lines: list[str] = []
        if env_path.exists():
            lines = env_path.read_text().splitlines()
        target_index = None
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("export ADMIN_JWT_PUBLIC_KEYS="):
                prefix = "export "
                value = stripped.split("=", 1)[1]
                target_index = idx
                break
            if stripped.startswith("ADMIN_JWT_PUBLIC_KEYS="):
                value = stripped.split("=", 1)[1]
                target_index = idx
                break
        else:
            value = ""

        if value:
            value = value.strip()
            if (value.startswith('"') and value.endswith('"')) or (
                value.startswith("'") and value.endswith("'")
            ):
                value = value[1:-1]
            if value:
                entries = json.loads(value)

        normalized = []
        if entries:
            for entry in entries:
                if not isinstance(entry, dict):
                    continue
                entry_kid = entry.get("kid")
                entry_key = entry.get("key")
                if not entry_kid or not entry_key:
                    continue
                try:
                    decoded = base64.b64decode(entry_key)
                    entry_key = base64.b64encode(decoded).decode("utf-8")
                except Exception:
                    entry_key = entry_key
                if entry_kid == kid:
                    continue
                normalized.append({"kid": entry_kid, "key": entry_key})

        normalized.append({"kid": kid, "key": public_key_b64})
        new_value = json.dumps(normalized)
        new_line = f"{prefix}ADMIN_JWT_PUBLIC_KEYS={new_value}"

        if target_index is None:
            lines.append(new_line)
        else:
            lines[target_index] = new_line

        env_path.parent.mkdir(parents=True, exist_ok=True)
        env_path.write_text("\n".join(lines) + "\n")

    def _configure_api_token_issuer(
        self, env_path: Path, kid: str, private_key_path: Path, public_key_b64: str
    ) -> None:
        lines = env_path.read_text().splitlines() if env_path.exists() else []
        with open(private_key_path, "rb") as handle:
            private_key_b64 = base64.b64encode(handle.read()).decode("utf-8")

        updates = {
            "API_JWT_PRIVATE_KEY_B64": private_key_b64,
            "API_JWT_PRIVATE_KEY_KID": kid,
            "API_JWT_PUBLIC_KEYS": json.dumps([{"kid": kid, "key": public_key_b64}]),
        }

        for key, value in updates.items():
            new_line = f"{key}={value}"
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith(f"{key}=") or stripped.startswith(f"export {key}="):
                    lines[idx] = new_line
                    break
            else:
                lines.append(new_line)

        env_path.parent.mkdir(parents=True, exist_ok=True)
        env_path.write_text("\n".join(lines) + "\n")
