#!/usr/bin/env python3
"""Admin JWT helpers for the DNA CLI."""

from __future__ import annotations

import base64
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

_USER_DATA_DIR = Path.home() / ".dna"
_ACTIVE_KEY_FILE = _USER_DATA_DIR / "admin_jwt_active.json"


@dataclass(frozen=True)
class AdminKeyPair:
    kid: str
    private_key_path: Path
    public_key_pem: str
    public_key_b64: str


def _ensure_user_dir() -> None:
    _USER_DATA_DIR.mkdir(exist_ok=True)


def _private_key_path(kid: str) -> Path:
    return _USER_DATA_DIR / f"admin_jwt_{kid}.pem"


def _public_key_path(kid: str) -> Path:
    return _USER_DATA_DIR / f"admin_jwt_{kid}.pub.pem"


def generate_kid() -> str:
    return f"admin-{uuid4().hex[:12]}"


def create_key_pair(kid: str | None = None) -> AdminKeyPair:
    _ensure_user_dir()
    if not kid:
        kid = generate_kid()

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )

    private_path = _private_key_path(kid)
    public_path = _public_key_path(kid)

    fd = os.open(private_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(private_pem)

    with open(public_path, "wb") as handle:
        handle.write(public_pem)

    public_pem_str = public_pem.decode("utf-8")
    public_b64 = base64.b64encode(public_pem).decode("utf-8")

    _set_active_key(kid, private_path)

    return AdminKeyPair(
        kid=kid,
        private_key_path=private_path,
        public_key_pem=public_pem_str,
        public_key_b64=public_b64,
    )


def _set_active_key(kid: str, private_key_path: Path) -> None:
    data = {"kid": kid, "private_key_path": str(private_key_path)}
    with open(_ACTIVE_KEY_FILE, "w") as handle:
        json.dump(data, handle, indent=2)


def load_active_key() -> tuple[str, Path]:
    if not _ACTIVE_KEY_FILE.exists():
        raise RuntimeError("No active admin key pair found. Run 'dna auth create-key-pair'.")
    with open(_ACTIVE_KEY_FILE) as handle:
        data = json.load(handle)
    kid = data.get("kid")
    path = data.get("private_key_path")
    if not kid or not path:
        raise RuntimeError("Active admin key file is invalid. Recreate key pair.")
    private_path = Path(path)
    if not private_path.exists():
        raise RuntimeError("Active admin private key file missing. Recreate key pair.")
    return str(kid), private_path


def load_private_key(kid: str | None = None) -> tuple[str, str]:
    if kid:
        private_path = _private_key_path(kid)
        if not private_path.exists():
            raise RuntimeError(f"Private key not found for kid={kid}")
        with open(private_path) as handle:
            return kid, handle.read()
    active_kid, private_path = load_active_key()
    with open(private_path) as handle:
        return active_kid, handle.read()


def make_admin_jwt(
    private_key_pem: str,
    kid: str,
    subject: str = "dna-cli",
    ttl_seconds: int = 300,
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
    }
    return jwt.encode(
        payload,
        private_key_pem,
        algorithm="RS256",
        headers={"kid": kid},
    )
