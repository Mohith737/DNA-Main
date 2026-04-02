from __future__ import annotations

import pytest
from cryptography.hazmat.primitives import serialization

from app.auth.api_jwt_keys import ApiJwtKeyProvider, ApiJwtKeyProviderUnavailable
from tests.admin_jwt import TEST_ADMIN_PUBLIC_KEY


def _int_to_b64url(value: int) -> str:
    encoded = value.to_bytes((value.bit_length() + 7) // 8, "big")
    import base64

    return base64.urlsafe_b64encode(encoded).decode("utf-8").rstrip("=")


def _jwk_for_public_key(public_key_pem: str, kid: str) -> dict[str, str]:
    key_obj = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
    numbers = key_obj.public_numbers()
    return {
        "kty": "RSA",
        "kid": kid,
        "use": "sig",
        "alg": "RS256",
        "n": _int_to_b64url(numbers.n),
        "e": _int_to_b64url(numbers.e),
    }


@pytest.mark.asyncio
async def test_provider_refreshes_on_kid_miss_and_accepts_rotated_key() -> None:
    first = {"keys": [_jwk_for_public_key(TEST_ADMIN_PUBLIC_KEY, "kid-a")]}
    second = {"keys": [_jwk_for_public_key(TEST_ADMIN_PUBLIC_KEY, "kid-b")]}
    responses = [first, second]
    calls = 0

    async def fetcher(_: str, __: float) -> dict[str, object]:
        nonlocal calls
        calls += 1
        return responses.pop(0)

    provider = ApiJwtKeyProvider(
        jwks_url="https://example.test/.well-known/jwks.json",
        timeout_seconds=0.1,
        retry_attempts=1,
        cache_ttl_seconds=3600,
        fetcher=fetcher,
    )

    key_a = await provider.get_key("kid-a")
    assert key_a is not None

    key_b = await provider.get_key("kid-b")
    assert key_b is not None
    assert calls == 2


@pytest.mark.asyncio
async def test_provider_returns_none_when_kid_unknown_after_refresh() -> None:
    payload = {"keys": [_jwk_for_public_key(TEST_ADMIN_PUBLIC_KEY, "kid-a")]}
    calls = 0

    async def fetcher(_: str, __: float) -> dict[str, object]:
        nonlocal calls
        calls += 1
        return payload

    provider = ApiJwtKeyProvider(
        jwks_url="https://example.test/.well-known/jwks.json",
        timeout_seconds=0.1,
        retry_attempts=1,
        cache_ttl_seconds=3600,
        fetcher=fetcher,
    )

    missing = await provider.get_key("kid-missing")
    assert missing is None
    assert calls == 1


@pytest.mark.asyncio
async def test_provider_raises_unavailable_after_retry_exhaustion() -> None:
    calls = 0

    async def fetcher(_: str, __: float) -> dict[str, object]:
        nonlocal calls
        calls += 1
        raise RuntimeError("boom")

    provider = ApiJwtKeyProvider(
        jwks_url="https://example.test/.well-known/jwks.json",
        timeout_seconds=0.1,
        retry_attempts=2,
        cache_ttl_seconds=3600,
        fetcher=fetcher,
    )

    with pytest.raises(ApiJwtKeyProviderUnavailable):
        await provider.get_key("kid-a")

    assert calls == 2
