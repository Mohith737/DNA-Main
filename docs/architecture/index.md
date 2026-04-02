# DNA Architecture
**Status:** Baseline decisions captured (March 5, 2026)

DNA is a headless HRMS platform for consulting companies. The API is the product interface. The CLI is the primary client surface for humans and agents.

This architecture uses progressive disclosure:
- `index.md` contains final constraints and core flow.
- Linked documents contain implementation-level guidance.

## Scope
- In scope: backend APIs, data/domain boundaries, authorization, async orchestration, CLI contract, testing, operations.
- Out of scope: frontend architecture.

## Final Constraints
1. API-first and CLI-first: every business capability must be available through API and CLI.
2. Authentication is JWT verification only: externally issued RS256 JWTs validated via configured JWKS URL.
3. Token issuance is out of scope for DNA.
4. Every request must specify tenant; JWT tenant claim and request tenant must match.
5. Multi-tenant model is shared database with strict `tenant_id` partitioning on all business tables.
6. SQLAlchemy queries must automatically inject tenant filter predicates.
7. All mutations (`POST`, `PUT`, `PATCH`, `DELETE`) require `Idempotency-Key`.
8. Cross-domain read contracts are `vw_*` SQL views owned by the source domain.
9. View evolution is additive-only: no breaking column changes/removals.
10. Alembic controls table and view definitions with linear migration history.
11. Async orchestration is mandatory and uses Temporal.
12. Authorization is ABAC with an in-process Python policy engine injected via dependency injection; tenant-specific implementations are resolved per request while preserving the same `PolicyEngine` contract.
13. Errors use RFC 7807 plus `code`, `correlation_id`, and `remediation_hint`.
14. Dependency injection uses explicit startup object-graph assembly; request-scoped runtime dependencies are passed via `RequestContext`.
15. Service methods use typed request/response DTO contracts for both mutations and reads; list reads use cursor pagination only.
16. Cross-domain reads must join only against published `vw_*` interfaces and must not call another domain service in read paths.
17. Policy evaluation uses action/read-one/read-many decision contracts; services load facts and build typed authorization requests before evaluation.
18. Tenant-specific policy behavior must be resolved via a DI `TenantPolicyResolver` that returns a `PolicyEngine` for `tenant_id`; unresolved tenant policy resolution fails closed.
19. Policy outputs must conform to canonical schemas (`reason_code` catalog, `filter_spec`, `view_scope`) and tenant engines must pass shared conformance tests.
20. Tenant policy/config is a horizontal platform capability with a minimal contract (`TenantPolicyResolver`, `TenantConfigService`, typed flags, default->override precedence, immutable config-change audit trail) and explicitly excludes dynamic policy authoring/plugin runtime in the current phase.

## Core Request Lifecycle
1. API receives request and assigns/propagates `correlation_id`.
2. JWT is validated against JWKS; tenant claim and request tenant are validated.
3. For mutations, idempotency check validates `Idempotency-Key` and request hash.
4. Route maps payload into typed command/query models.
5. FastAPI builds `RequestContext` for the request and injects service dependencies via `Depends`.
6. Domain service executes with typed request and `RequestContext` (`tenant_id`, `subject`, `correlation_id`, `session`, and other request-scoped runtime handles).
7. Nested service calls must pass the same `RequestContext` to preserve unit-of-work and traceability.
8. For writes, state change, audit event, and outbox event commit atomically.
9. Outbox relay starts Temporal workflow/activity execution.
10. API returns typed response or problem details.

## HRMS Domain Map
- Accounts
- Workforce Core
- Staffing and Allocation
- Time and Leave
- Project Delivery Oversight
- Sales and CRM
- Billing Inputs and Finance Operations
- Legal and Compliance

## Runtime Dependencies
- Required: API service, PostgreSQL, Temporal.
- Optional: external IdP, object storage, search/indexing.

## Detailed Documents
- [Architecture Decision Backlog (Authoritative)](./decision-backlog.md)
- [Full ERP Bounded Context Map (v1)](./bounded-context-map.md)
- [Domain Blueprint Template](./domain-blueprint-template.md)
- [Sales and CRM Blueprint](./domains/sales-crm-blueprint.md)
- [Time/Timesheets Blueprint](./domains/time-timesheets-blueprint.md)
- [Shared Semantic Kernel (v1)](./shared-semantic-kernel.md)
- [Global Reference Data Strategy (v1)](./reference-data-strategy-v1.md)
- [API Contracts and Idempotency](./api-contracts.md)
- [CLI-First Architecture](./cli-first.md)
- [Security, AuthN, AuthZ, and Audit](./security-authz-audit.md)
- [Domain Model and Data Boundaries](./domain-data.md)
- [Async Processing and Temporal](./async-integrations.md)
- [Quality, Testing, and Operations](./quality-operations.md)
- [Reference Domain Playbook and Adoption Checklist](./reference-domain-playbook.md)
