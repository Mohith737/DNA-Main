# Quality, Testing, and Operations

## Testing Strategy
- Service/domain tests for policy and workflow logic.
- API integration tests against PostgreSQL.
- CLI integration tests against real OpenAPI-driven command surface.
- Temporal workflow/activity tests for retry and failure semantics.

## Default High-Confidence Integration Runtime
- Default integration mode must be close to production while staying lightweight:
  - infrastructure in containers: PostgreSQL + Temporal server
  - application runtime as local processes: API, outbox relay, Temporal worker
- Test runs assume servers are already running and healthy; test harness performs preflight checks and fails fast with actionable errors.
- Runtime configuration (URLs, credentials, queue names, retry knobs) must be injected via environment variables and `.env` files with a documented test profile.
- Use a deterministic setup phase before tests:
  - migrations at latest head
  - clean data reset policy
  - test-specific runtime flags (for example short reminder delays)

## Time and Clock Control Policy
- Unit tests are the source of truth for time-sensitive business invariants and must use injected clock abstractions/fake clocks.
- Integration tests use real wall clock for orchestration confidence and must avoid brittle exact timestamp assertions.
- Integration tests must use short delay configuration and bounded polling (`eventually` helpers) rather than long sleeps.
- Workflow-level tests may use Temporal test utilities for virtual time to validate timers/retries without long waits.
- Do not call system time (`datetime.now`, `utcnow`) directly inside core domain logic when an injected clock is available.

## External Dependency Testing (No Mocking by Default)
- Third-party integrations should be validated against stateful fake services instead of mocking libraries.
- Fake services must expose reset and inspection endpoints so tests can assert side effects blackbox-style:
  - reset state
  - record inbound requests
  - query delivered events/messages
- Tests should assert business output through API/read contracts first, then assert side effects via fake-service state.

## Test Data and Isolation
- Provide reusable scaffold-data builders per domain for minimal valid business context.
- Isolation baseline:
  - unique tenant IDs and idempotency keys per test
  - deterministic DB cleanup between tests
  - unique workflow IDs (and optionally task queue suffixes) per test scenario

## Request Context Pattern
- API entrypoints construct a typed `RequestContext` and pass it to services.
- `RequestContext` must include `tenant_id`, `correlation_id`, and `actor_user_id`.
- Service entrypoints fail closed when request context is missing or mismatched.
- Tests must cover missing-tenant, actor-mismatch, and correlation propagation scenarios.

## Authorization Test Matrix
- Every protected action must have allow/deny tests across:
  - role/subject attributes
  - tenant context
  - workflow state
  - ownership/reporting hierarchy
  - sharing relationships
- Tenant-specific policy variants require dedicated regression tests.

## CI Guardrails
- Enforce import boundaries between API/services/data modules.
- Enforce strong typing for architecture-critical modules.
- Enforce linear migration checks.
- Enforce OpenAPI compatibility checks.
- Enforce generated CLI sync checks from OpenAPI.

## Observability Baseline
- Structured logs with `tenant_id`, `subject`, `domain`, `operation`, `correlation_id`.
- Metrics:
  - API latency/error rates
  - idempotency conflicts
  - policy deny rates by `code`
  - Temporal queue lag/retries/dead letters
- Tracing across API, DB, outbox relay, and Temporal workers.

## Reliability Baseline
- Define SLOs for API and workflow completion.
- Define RPO/RTO and backup restore verification cadence.
- Keep runbooks for auth failures, DB issues, queue backlog, and dead-letter spikes.
