from __future__ import annotations

from typing import Any, Protocol
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator

from app.core.request_context import RequestContext


class ActionAuthorizationRequest(BaseModel):
    actor_user_id: int
    tenant_id: str
    action: str
    resource_type: str
    resource_id: str | None = None
    facts: dict[str, Any] = Field(default_factory=dict)


class ReadOneAuthorizationRequest(BaseModel):
    actor_user_id: int
    tenant_id: str
    resource_type: str
    resource_id: str
    facts: dict[str, Any] = Field(default_factory=dict)


class ReadManyAuthorizationRequest(BaseModel):
    actor_user_id: int
    tenant_id: str
    resource_type: str
    facts: dict[str, Any] = Field(default_factory=dict)


class AuthorizationDecision(BaseModel):
    allowed: bool
    decision_id: str
    reason_code: str
    filter_user_ids: list[int] | None = None
    filter_spec: dict[str, Any] | None = None
    view_scope: dict[str, Any] | None = None

    @model_validator(mode="after")
    def _sync_filter_fields(self) -> AuthorizationDecision:
        """
        Preserve legacy `filter_user_ids` while standardizing on `filter_spec`.
        """
        if self.filter_spec is None and self.filter_user_ids is not None:
            self.filter_spec = {"user_ids": list(self.filter_user_ids)}
        if self.filter_user_ids is None and self.filter_spec is not None:
            user_ids = self.filter_spec.get("user_ids")
            if isinstance(user_ids, list) and all(isinstance(v, int) for v in user_ids):
                self.filter_user_ids = user_ids
        return self


class PolicyEngine(Protocol):
    def authorize_action(
        self, request: ActionAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision: ...

    def authorize_read_one(
        self, request: ReadOneAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision: ...

    def authorize_read_many(
        self, request: ReadManyAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision: ...


class TenantPolicyResolver(Protocol):
    def resolve(self, tenant_id: str) -> PolicyEngine | None: ...


class TenantPolicyConfig(BaseModel):
    policy_engine: str


class TenantConfig(BaseModel):
    policy: TenantPolicyConfig


class TenantConfigService(Protocol):
    def get_config(self, tenant_id: str) -> TenantConfig: ...


class AllowAllPolicyEngine:
    def authorize_action(
        self, request: ActionAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(allowed=True, decision_id=str(uuid4()), reason_code="ALLOWED")

    def authorize_read_one(
        self, request: ReadOneAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(allowed=True, decision_id=str(uuid4()), reason_code="ALLOWED")

    def authorize_read_many(
        self, request: ReadManyAuthorizationRequest, context: RequestContext
    ) -> AuthorizationDecision:
        _ = (request, context)
        return AuthorizationDecision(allowed=True, decision_id=str(uuid4()), reason_code="ALLOWED")


class StaticTenantPolicyResolver:
    def __init__(self, engines: dict[str, PolicyEngine]) -> None:
        self._engines = engines

    def resolve(self, tenant_id: str) -> PolicyEngine | None:
        return self._engines.get(tenant_id)


class StaticTenantConfigService:
    """
    In-memory config service honoring platform-default -> tenant-override precedence.
    """

    def __init__(self, default_config: TenantConfig, overrides: dict[str, TenantConfig]) -> None:
        self._default = default_config
        self._overrides = overrides

    def get_config(self, tenant_id: str) -> TenantConfig:
        return self._overrides.get(tenant_id, self._default)


class ConfigBackedTenantPolicyResolver:
    def __init__(
        self, config_service: TenantConfigService, policy_engines: dict[str, PolicyEngine]
    ) -> None:
        self._config_service = config_service
        self._policy_engines = policy_engines

    def resolve(self, tenant_id: str) -> PolicyEngine | None:
        config = self._config_service.get_config(tenant_id)
        return self._policy_engines.get(config.policy.policy_engine)
