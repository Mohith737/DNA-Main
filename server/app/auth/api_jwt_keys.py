from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Any

import httpx
from jwt.algorithms import RSAAlgorithm

from app.core.config import get_settings


class ApiJwtKeyProviderUnavailable(RuntimeError):
    pass


class ApiJwtKeyProvider:
    def __init__(
        self,
        *,
        jwks_url: str,
        timeout_seconds: float,
        retry_attempts: int,
        cache_ttl_seconds: int,
        fetcher: Callable[[str, float], Awaitable[dict[str, Any]]] | None = None,
    ) -> None:
        self._jwks_url = jwks_url
        self._timeout_seconds = timeout_seconds
        self._retry_attempts = max(1, retry_attempts)
        self._cache_ttl_seconds = max(1, cache_ttl_seconds)
        self._fetcher = fetcher or self._default_fetcher
        self._keys_by_kid: dict[str, Any] = {}
        self._cache_expires_at = 0.0
        self._lock = asyncio.Lock()

    async def get_key(self, kid: str) -> Any | None:
        cached = self._get_cached_key(kid)
        if cached is not None:
            return cached

        await self._refresh(force=True)
        return self._keys_by_kid.get(kid)

    def _get_cached_key(self, kid: str) -> Any | None:
        if time.monotonic() >= self._cache_expires_at:
            return None
        return self._keys_by_kid.get(kid)

    async def _refresh(self, *, force: bool = False) -> None:
        async with self._lock:
            if not force and time.monotonic() < self._cache_expires_at:
                return

            payload = await self._fetch_with_retries()
            keys = payload.get("keys")
            if not isinstance(keys, list):
                raise ApiJwtKeyProviderUnavailable("Invalid JWKS payload")

            parsed: dict[str, Any] = {}
            for raw in keys:
                if not isinstance(raw, dict):
                    continue
                kid = raw.get("kid")
                if not isinstance(kid, str) or not kid:
                    continue
                parsed_key = RSAAlgorithm.from_jwk(json.dumps(raw))
                parsed[kid] = parsed_key

            self._keys_by_kid = parsed
            self._cache_expires_at = time.monotonic() + self._cache_ttl_seconds

    async def _fetch_with_retries(self) -> dict[str, Any]:
        last_error: Exception | None = None
        for _ in range(self._retry_attempts):
            try:
                return await self._fetcher(self._jwks_url, self._timeout_seconds)
            except Exception as exc:  # pragma: no cover - precise error type is adapter-specific
                last_error = exc
        raise ApiJwtKeyProviderUnavailable("Unable to fetch JWKS") from last_error

    async def _default_fetcher(self, url: str, timeout_seconds: float) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()


class StaticApiJwtKeyProvider:
    def __init__(self, key_map: dict[str, str]) -> None:
        self._key_map = key_map

    async def get_key(self, kid: str) -> Any | None:
        return self._key_map.get(kid)


def _load_static_api_public_keys() -> dict[str, str]:
    import base64

    settings = get_settings()
    key_entries = settings.api_jwt_public_keys or settings.admin_jwt_public_keys
    key_map: dict[str, str] = {}
    for entry in key_entries:
        try:
            decoded = base64.b64decode(entry.key)
            key_map[entry.kid] = decoded.decode("utf-8")
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError(f"Invalid API_JWT_PUBLIC_KEYS entry for kid={entry.kid}") from exc
    return key_map


@lru_cache
def get_api_jwt_key_provider() -> ApiJwtKeyProvider | StaticApiJwtKeyProvider:
    settings = get_settings()
    if settings.api_jwt_jwks_url:
        return ApiJwtKeyProvider(
            jwks_url=settings.api_jwt_jwks_url,
            timeout_seconds=settings.api_jwt_jwks_timeout_seconds,
            retry_attempts=settings.api_jwt_jwks_retry_attempts,
            cache_ttl_seconds=settings.api_jwt_jwks_cache_ttl_seconds,
        )

    if settings.env in {"development", "test"}:
        return StaticApiJwtKeyProvider(_load_static_api_public_keys())

    raise RuntimeError("API_JWT_JWKS_URL is required outside development/test")
