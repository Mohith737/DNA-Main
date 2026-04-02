from __future__ import annotations

from app.core.policy import (
    AllowAllPolicyEngine,
    AuthorizationDecision,
    ConfigBackedTenantPolicyResolver,
    StaticTenantConfigService,
    TenantConfig,
    TenantPolicyConfig,
)


def test_authorization_decision_derives_filter_spec_from_legacy_user_ids() -> None:
    decision = AuthorizationDecision(
        allowed=True,
        decision_id="d-1",
        reason_code="ALLOWED",
        filter_user_ids=[7, 8],
    )

    assert decision.filter_spec == {"user_ids": [7, 8]}


def test_authorization_decision_derives_legacy_user_ids_from_filter_spec() -> None:
    decision = AuthorizationDecision(
        allowed=True,
        decision_id="d-2",
        reason_code="ALLOWED",
        filter_spec={"user_ids": [2, 3]},
    )

    assert decision.filter_user_ids == [2, 3]


def test_config_backed_resolver_uses_tenant_override_then_default() -> None:
    config_service = StaticTenantConfigService(
        default_config=TenantConfig(policy=TenantPolicyConfig(policy_engine="default_engine")),
        overrides={
            "tenant-a": TenantConfig(policy=TenantPolicyConfig(policy_engine="special_engine"))
        },
    )
    default_engine = AllowAllPolicyEngine()
    special_engine = AllowAllPolicyEngine()
    resolver = ConfigBackedTenantPolicyResolver(
        config_service=config_service,
        policy_engines={
            "default_engine": default_engine,
            "special_engine": special_engine,
        },
    )

    assert resolver.resolve("tenant-a") is special_engine
    assert resolver.resolve("tenant-b") is default_engine


def test_config_backed_resolver_returns_none_when_engine_key_missing() -> None:
    config_service = StaticTenantConfigService(
        default_config=TenantConfig(policy=TenantPolicyConfig(policy_engine="missing_engine")),
        overrides={},
    )
    resolver = ConfigBackedTenantPolicyResolver(config_service=config_service, policy_engines={})

    assert resolver.resolve("tenant-x") is None
