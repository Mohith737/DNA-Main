from __future__ import annotations

import pytest

from app.auth.api_tokens import ApiTokenIssuerUnavailable, validate_api_token_issuer_config
from app.core.config import Settings


def test_validate_api_token_issuer_config_rejects_missing_key_material() -> None:
    settings = Settings(
        api_jwt_private_key=None,
        api_jwt_private_key_b64=None,
        api_jwt_private_key_kid=None,
    )
    with pytest.raises(ApiTokenIssuerUnavailable) as excinfo:
        validate_api_token_issuer_config(settings)
    assert "API_JWT_PRIVATE_KEY_B64" in str(excinfo.value)
    assert "API_JWT_PRIVATE_KEY_KID" in str(excinfo.value)


def test_validate_api_token_issuer_config_rejects_invalid_base64() -> None:
    settings = Settings(
        api_jwt_private_key="",
        api_jwt_private_key_b64="not-base64",
        api_jwt_private_key_kid="dev-kid",
    )
    with pytest.raises(ApiTokenIssuerUnavailable) as excinfo:
        validate_api_token_issuer_config(settings)
    assert "API_JWT_PRIVATE_KEY_B64 is invalid base64 PEM data" in str(excinfo.value)
