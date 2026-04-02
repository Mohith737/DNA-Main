from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dna_cli.commands.auth import AuthCommand
from dna_cli.lib.auth import Credentials
from dna_cli.lib.command_context import CommandContext


def _command() -> AuthCommand:
    return AuthCommand(CommandContext())


def test_login_stores_credentials(monkeypatch) -> None:
    monkeypatch.setattr("dna_cli.commands.auth.get_active_env", lambda: "local")
    monkeypatch.setattr("dna_cli.commands.auth.validate_env", lambda name: name in {"local", "dev"})
    monkeypatch.setattr(
        "dna_cli.commands.auth.Environment.from_name",
        lambda name: type("Env", (), {"name": name, "base_url": "http://localhost:5173"})(),
    )
    stored: dict[str, Credentials] = {}

    def _store(env_name: str, creds: Credentials) -> None:
        stored[env_name] = creds

    monkeypatch.setattr("dna_cli.commands.auth.store_credentials", _store)

    result = _command().execute([
        "login",
        "--access-token",
        "token-123",
        "--tenant-id",
        "tenant-test",
        "--expires-in",
        "7200",
    ])

    assert result == 0
    assert "local" in stored
    assert stored["local"].access_token == "token-123"
    assert stored["local"].tenant_id == "tenant-test"
    assert stored["local"].token_type == "Bearer"
    assert stored["local"].expires_at > datetime.now(UTC)


def test_login_missing_token_or_tenant_id_returns_error(monkeypatch, capsys) -> None:
    monkeypatch.setattr("dna_cli.commands.auth.get_active_env", lambda: "local")
    monkeypatch.setattr("dna_cli.commands.auth.validate_env", lambda name: name in {"local", "dev"})

    result = _command().execute(["login"])

    assert result == 1
    stderr = capsys.readouterr().err
    assert "JWT mode requires explicit token input" in stderr
    assert "dna auth impersonate <email>" in stderr


def test_get_credentials_guidance_mentions_jwt_login(monkeypatch) -> None:
    from dna_cli.lib.auth import get_credentials

    monkeypatch.setattr("dna_cli.lib.auth._load_credentials", lambda _env_name: None)
    monkeypatch.setattr(
        "dna_cli.lib.auth.Environment.from_active",
        lambda: type("Env", (), {"name": "local", "base_url": "http://localhost:5173"})(),
    )

    async def _run() -> str:
        try:
            await get_credentials(None)
        except RuntimeError as exc:
            return str(exc)
        return ""

    import asyncio

    message = asyncio.run(_run())
    assert "dna auth impersonate <email>" in message
    assert "--access-token <token> --tenant-id <tenant-id>" in message
