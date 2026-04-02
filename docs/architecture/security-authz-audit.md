# Security, AuthN, AuthZ, and Audit

## Authentication
- DNA APIs accept externally issued JWTs only.
- JWT signing algorithm: RS256.
- Verification keys are loaded from configured JWKS URL.
- Token issuance, refresh, and login UX are out of scope for DNA.

## Required Claims
- `sub`: subject identifier.
- `tenant_id`: caller tenant.
- `exp`: expiration.
- `user_id`: numeric actor identifier used for domain ownership and audit joins.
- Additional claims allowed per tenant security requirements.

Identity mapping rule:
- `sub` is required as the canonical identity subject.
- `user_id` is required as the internal actor id used by services and persistence.

## Tenant Validation
- Every request must provide tenant context.
- Request tenant must match JWT `tenant_id` claim.
- Tenant mismatch is denied.

## Dependency Injection and Request Context
- Startup is responsible for building the application object graph explicitly.
- Long-lived and thread-safe dependencies use constructor injection (for example: policy engine, repositories, service collaborators, external clients).
- Request-scoped runtime dependencies are passed through a `RequestContext` argument on service methods.
- In FastAPI entrypoints, `Depends` resolves services from the startup object graph and creates a `RequestContext` at request start.
- `RequestContext` includes request-scoped metadata and handles such as:
  - actor/subject and auth claims
  - `tenant_id`
  - `correlation_id` / request id
  - source IP when available
  - `AsyncSession` (unit-of-work for the request)
- Services calling other services must pass the same `RequestContext` instance.
- Services must not create a new `AsyncSession`; they must use `RequestContext.session`.

## Authorization
- Authorization model is ABAC and is mandatory.
- Authorization checks run in service layer before reads and writes.
- Policies must support workflow state, reporting hierarchy, ownership, sharing, and tenant-specific rules.
- Policy engine runs in-process as Python code behind the `PolicyEngine` interface.
- Dependency injection must resolve a tenant-specific `PolicyEngine` implementation for each request.
- Architecture standardizes policy request/response contracts and enforcement points, not internal rule authoring format.
- Policy contracts must follow the same service pattern: typed request + `RequestContext` -> typed response or business exception.

## Policy Engine Contract
- `PolicyEngine` is a domain contract with three operations:
  - authorize mutation/action
  - authorize read-one
  - authorize list/read-many
- Operation naming can vary by implementation, but contract semantics are fixed.
- Every policy response must include:
  - `allowed` (boolean)
  - `decision_id`
  - `reason_code` (stable machine-readable denial/allow reason)

## Tenant Policy Resolution Contract
- Runtime must expose a `TenantPolicyResolver` contract through dependency injection.
- Resolver input is request tenant context (`tenant_id` from `RequestContext`).
- Resolver output is a `PolicyEngine` implementation for that tenant.
- Services must remain unaware of tenant-specific implementation details and depend only on `PolicyEngine`.
- If no tenant engine can be resolved, authorization must fail closed (deny-by-default) with a stable problem `code` and remediation guidance.
- Tenant policy/config is a horizontal platform capability, not a bounded context.
- Runtime must also expose `TenantConfigService` for typed tenant feature/policy configuration lookup.
- Configuration precedence is fixed: platform default -> tenant override.
- Missing tenant configuration falls back to platform defaults and must not fail request handling by itself.

## Decision Shape Contracts
- `reason_code` values must come from a centrally governed, versioned catalog of stable identifiers.
- `reason_code` identifiers are additive-only; removals/semantic re-use are breaking changes.
- `filter_spec` and `view_scope` must follow canonical typed schemas shared across domains.
- Domain-specific extensions to `filter_spec` and `view_scope` are allowed only through additive fields that preserve base compatibility.

## Policy Conformance Requirements
- Every tenant-specific `PolicyEngine` implementation must pass a shared conformance suite.
- Minimum conformance coverage:
  - action/read-one/read-many return required decision fields with valid shapes
  - allow/deny semantics are deterministic for identical input
  - unresolved tenant policy resolution fails closed
  - `reason_code`, `filter_spec`, and `view_scope` outputs conform to canonical schemas
- Conformance tests are mandatory CI gates for policy engine changes.

## Action-Specific Typed Authorization Requests
- Authorization inputs should be concrete typed models per use case (for example `AuthorizeSubmitTimesheetRequest`), with a small shared base for common identity/resource fields.
- Services must not force business request DTOs to inherit from authorization DTOs.
- A service receives business request DTO (for example `SubmitTimesheetRequest`), loads required facts, then constructs the action-specific authorization request DTO.
- This preserves domain request clarity while keeping policy inputs explicit and strongly typed.

## Policy Facts and Fact Loading
- Policy decisions may require facts not present in caller input (for example resource owner, workflow state, period boundaries).
- Fact loading is the service responsibility before calling `PolicyEngine`.
- Fact loading must use the same `RequestContext.session` and tenant constraints as the command/query execution path.
- Policy engines evaluate provided facts and must not perform ad hoc cross-domain data access on their own.

## Read Decision Semantics
- For read-one authorization responses:
  - `view_scope` defines what portions of the object are visible (field/section projection and masking contract).
- For list authorization responses:
  - `filter_spec` defines mandatory record-level constraints to restrict visible rows.
  - optional `view_scope` may further restrict returned fields.
- `view_scope` is projection/masking semantics.
- `filter_spec` is `WHERE` predicate semantics.

## Obligations
- Obligations are optional additional requirements attached to a decision that are not covered by `view_scope` or `filter_spec`.
- Examples: require business justification, step-up auth, force audit annotation, cap maximum page size.
- Start without obligations if not needed; add when cross-cutting enforcement requirements appear.

## Audit
- Sensitive operations must emit immutable audit records.
- Required fields:
  - actor subject
  - tenant
  - action
  - target type/id
  - policy decision id or rule id
  - timestamp
  - correlation id
  - business reason when applicable

## Error Semantics
- Denials use problem details with stable `code` and `remediation_hint` for agent correction loops.

## Data Protection
- Secrets and token material are never logged.
- Access to production data follows audited break-glass procedures.
