# API Contracts and Idempotency

## Goals
- Keep API contracts stable for generated CLI usage.
- Make retries safe and deterministic.
- Keep errors machine-readable and actionable.

## API Shape
- Versioned namespace: `/api/v1`.
- Resource-first conventions with standard verbs.
- Action endpoints when needed:
  - `POST /{resource}/{id}/{action}`
  - `POST /{resources}/{action}` for multi-object actions.

## Service Contract Shape
- Service methods use typed request and response DTOs (Pydantic) for both writes and reads.
- Command shape for mutations:
  - `service_method(request: <ActionRequest>, context: RequestContext) -> <ActionResponse>`
- Query shape for single-object reads:
  - `service_method(request: <GetResourceRequest>, context: RequestContext) -> <GetResourceResponse>`
- Query shape for list reads:
  - `service_method(request: <ListResourcesRequest>, context: RequestContext) -> <ListResourcesResponse>`
- Services return typed responses or raise business exceptions; transport concerns remain in API layer.

## Authorization Integration in Services
- Services are policy enforcement points for both mutations and reads.
- Service flow is:
  - validate typed request
  - load domain facts required for policy evaluation
  - build typed authorization request DTO
  - call policy engine with `RequestContext`
  - on deny, raise business authorization exception
  - on allow, execute query/mutation and shape response per policy decision
- Business request DTOs and authorization request DTOs are separate models; they are intentionally not the same class hierarchy.

## Compatibility Rules
- Allowed without version bump:
  - new optional request fields
  - new response fields
  - new endpoints
- Requires version bump (`/api/v2`):
  - removed/renamed fields
  - changed field types/semantics
  - endpoint removals
- Deprecation minimum window: 6 months.

## Tenant and Identity Requirements
- Every request carries tenant identifier.
- Tenant in request must match tenant in verified JWT claim.
- Missing or mismatched tenant returns `403` problem detail.

## Idempotency Requirements
- `Idempotency-Key` is mandatory for `POST`, `PUT`, `PATCH`, and `DELETE`.
- Server stores: method, route, caller, tenant, payload hash, status, response metadata, timestamps.
- Behavior:
  - same key + same payload hash + same caller + same tenant => replay cached response
  - same key + different payload hash => `409 Conflict`
  - duplicate while in progress => `409 Conflict` with retry guidance
- Retention default: 24 hours.

## Error Contract
- All non-2xx responses use RFC 7807 structure.
- Required extension fields:
  - `code`
  - `correlation_id`
  - `remediation_hint`
- Validation responses include field-level issue details.

## Correlation
- API must accept or create `X-Correlation-Id`.
- Response must return correlation id header.
- Correlation id is propagated to logs, audits, outbox, and Temporal payload metadata.

## Pagination and Filtering
- List APIs support cursor pagination only (`cursor`, `next_cursor`, `limit`).
- Offset/page-number pagination is not allowed.
- Cursors are opaque to clients and must encode a stable sort boundary.
- Every list endpoint must define deterministic sort order; include a unique tie-breaker field.
- Filtering uses explicit query params mapped into a typed list request DTO.
- Search uses explicit query params mapped into a typed list request DTO.
- Sorting uses `sort=field` and `sort=-field` with per-endpoint allowlisted fields only.
- List response DTOs must include:
  - `items`
  - `next_cursor` (nullable)
  - optional `has_more` when needed for clients
