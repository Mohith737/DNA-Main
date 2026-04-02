# Reference Domain Playbook and Adoption Checklist

This playbook captures what future domains should copy from the Time/Timesheets reference implementation.

## Source of Truth in Current Code
- API routes: `server/app/api/routes/timesheets.py`
- Core service logic: `server/app/services/timesheets.py`
- Idempotency service: `server/app/services/idempotency.py`
- Audit/outbox writer: `server/app/services/audit_outbox.py`
- Outbox relay to Temporal: `server/app/services/outbox_relay.py`
- Notification relay seam: `server/app/services/notifications_relay.py`
- Published read contracts DTO/service: `server/app/core/time_read_contracts.py`, `server/app/services/time_read_contracts.py`
- Published read contracts migration (`vw_*`): `server/app/db/migrations/versions/c1d2e3f4a5b6_add_time_read_contract_views.py`
- Integration tests: `server/tests/integration/test_projects_and_timesheets.py`, `server/tests/integration/test_timesheet_workflow.py`, `server/tests/integration/test_timesheet_policy_integration.py`, `server/tests/integration/test_timesheet_audit_outbox.py`, `server/tests/integration/test_time_reference_e2e.py`
- Fake-double toolkit: `server/tests/reference/fakes.py`, `server/tests/reference/factories.py`

## Naming Conventions to Reuse
- Domain event names: `<domain>.<aggregate>.<action>.v1` (example: `time.timesheet.submitted.v1`).
- Audit actions: `<domain>.<resource>.<action>` (example: `timesheet.week.approved`).
- API routes: plural resources under `/api/v1/<resource>` with resource-oriented transitions (example: `/weeks/{week_start}/submit`).
- Error codes: stable snake_case machine codes in problem details.
- DTOs: explicit intent in names (`Create*`, `Update*`, `*Out`, `*Query`, `*Page`).

## Test Strategy Template
- Start with failing integration tests at API/service boundaries for new behavior.
- Keep unit tests for pure business rules and relay edge cases.
- Prefer DB-backed integration tests over heavy mocking.
- Keep one “reference flow” integration test per domain that validates:
  - mutation -> audit/outbox persistence
  - relay processing side effects
  - idempotent replay behavior
- Keep policy deny tests and fail-closed tests for unresolved tenant policy.

## Fake-Double Pattern Template
- Use small fakes that implement domain protocols (Temporal client, dispatcher, preference resolver, policy resolver).
- Fakes should record calls and return deterministic outputs.
- Avoid mock-framework-specific expectations for core domain behavior.
- Put reusable fakes in `tests/reference/` and keep scenario-specific fakes local to each test module.

## Policy Integration Checklist (Copy/Paste)
- [ ] Every service entrypoint accepts `RequestContext` and `TenantPolicyResolver`.
- [ ] Service enforces actor/context invariants before data access.
- [ ] Service builds typed action/read-one/read-many authorization requests.
- [ ] Deny paths return stable `policy_denied` contract with reason visibility.
- [ ] Resolver fail-closed behavior is covered by integration tests.
- [ ] Policy filter outcomes (read-many scope) are covered by integration tests.

## Migration and Read-Contract Checklist (Copy/Paste)
- [ ] Domain-owned tables include tenant partitioning strategy and constraints.
- [ ] Additive migrations only; no breaking column removals/renames.
- [ ] Published cross-domain reads use `vw_*` contracts only.
- [ ] Read-contract DTOs mirror `vw_*` shape and include cursor fields.
- [ ] Query services enforce cursor pagination and deterministic ordering.
- [ ] Contract tests assert schema and behavioral stability.

## API and Idempotency Checklist (Copy/Paste)
- [ ] All mutations require `Idempotency-Key`.
- [ ] Idempotency scope includes tenant + actor + method + route + key.
- [ ] Replay returns original status/body for identical payload hash.
- [ ] Payload mismatch with same key returns conflict contract.
- [ ] In-progress duplicate requests return conflict contract.
- [ ] Correlation ID is propagated into audit/outbox records.

## Async and Notifications Checklist (Copy/Paste)
- [ ] Writes emit outbox events atomically with domain state.
- [ ] Outbox relay retries and caps attempts before marking failed.
- [ ] Workflow IDs are deterministic and idempotent-safe.
- [ ] Notification relay is idempotent per outbox event.
- [ ] Preference resolution is evaluated before delivery.
- [ ] Delivery status (`delivered|failed|skipped`) is persisted.

## Definition of Done Template (Per Task)
- [ ] Acceptance criteria mapped to explicit tests.
- [ ] Tests added first (red -> green -> refactor evidence in commit history).
- [ ] Architecture constraints checked for touched surfaces (tenant, policy, idempotency, audit, outbox, read contracts).
- [ ] `bd` task claimed/updated/closed.
- [ ] Commit created for the completed task before starting next one.
- [ ] Residual risks documented in task close-out notes.

## Anti-Patterns to Avoid
- Direct cross-domain table reads instead of `vw_*` contracts.
- Route handlers embedding business rules instead of typed services.
- Hidden authorization checks in middleware only; service must enforce too.
- Best-effort writes where domain state commits separately from outbox/audit.
- Generic error strings without stable machine codes.
- Over-mocking integration boundaries and missing DB-backed regression tests.
- Breaking API or view contracts instead of additive evolution.

## Adoption Order for a New Domain
1. Define bounded context, aggregate, and invariant vocabulary.
2. Add typed API DTOs and service interfaces.
3. Implement policy + idempotency + audit/outbox as non-optional baseline.
4. Add workflow/state transitions and integration tests.
5. Publish `vw_*` read contracts and query services.
6. Add relay tests (Temporal + notifications) and one reference E2E flow.
7. Run quality gates and close task with traceable commit.
