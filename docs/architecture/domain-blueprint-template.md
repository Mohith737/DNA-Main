# Domain Blueprint Template

**Status:** Standard template  
**Purpose:** provide a mandatory, uniform blueprint for each bounded context before implementation starts.

## How to Use
- Create one file per domain: `docs/architecture/domains/<domain-name>-blueprint.md`.
- Fill every section. Use `N/A` only when truly not applicable.
- A domain is implementation-ready only when all required sections are approved.

## 1) Domain Identity
- Domain name:
- Business purpose (2-4 sentences):
- Domain owner (team + accountable person):
- Upstream contexts:
- Downstream contexts:
- In-scope capabilities:
- Explicit out-of-scope capabilities:

## 2) Ubiquitous Language
- Canonical terms used by this domain:
- Terms imported from shared semantic kernel:
- Terms that are intentionally different from neighboring domains:

## 3) Ownership and Boundaries
- Write-owned entities/tables:
- Read-owned API resources:
- External data consumed:
- Allowed cross-context reads (`vw_*` only):
- Prohibited dependencies (private tables/services):

## 4) Data Model
- Core entities and identifiers:
- Required foreign references to other contexts:
- Tenant partitioning details (`tenant_id` enforcement points):
- Audit fields and immutable history requirements:
- Data classification (PII/sensitive/regulatory):
- Retention and deletion policy:

## 5) State Machines and Lifecycles
- Lifecycle entities:
- States:
- Allowed transitions:
- Transition guards (business rules):
- Authorization checks per transition:
- Timeout/escalation behavior:
- Cancellation/reopen rules:
- Idempotency requirements for lifecycle mutations:

## 6) API Contract Plan
- API resources and endpoints (`/api/v1/...`):
- Command/query DTO list:
- Cursor-pagination list endpoints:
- Filtering and sorting allowlists:
- Mutation idempotency-key behavior:
- RFC 7807 error codes and remediation hints:
- Backward compatibility and deprecation notes:

## 7) Authorization and Policy
- Policy decision points (action/read-one/read-many):
- Fact-loading requirements:
- Authorization request DTOs:
- `reason_code` values used:
- `filter_spec` / `view_scope` behavior:
- Deny-by-default/fail-closed handling:

## 8) Async and Events
- Outbox events emitted:
- Event names (`<context>.<entity>.<past_tense_action>`):
- Event schema versions:
- Temporal workflows/activities:
- Retry/backoff/dead-letter policy:
- Replay and idempotency handling:

## 9) Cross-Context Contracts
- Published `vw_*` contracts:
- Published event contracts:
- Consumed `vw_*` contracts:
- Consumed event contracts:
- Contract versioning plan:
- Breaking-change migration path:

## 10) Reference Data
- Reference sets owned by this domain:
- Tenant-scoped provisioning requirements:
- Append/deactivate rules for semantic changes:
- Allowed in-place non-semantic edits:
- Consumer access contracts (`vw_*_ref_v1`):

## 11) Notification and Document Integration
- Notification triggers owned by domain:
- Notification preference checks (if applicable):
- Document ownership semantics:
- Document storage/integration points:

## 12) Observability and Operations
- Required logs (fields):
- Metrics:
- Traces:
- Runbooks:
- Operational dashboards/alerts:

## 13) Reliability and NFR Tier
- Assigned reliability tier:
- API SLO/SLI:
- Workflow SLO/SLI:
- RTO/RPO:
- Scale assumptions:
- Load and failure test requirements:

## 14) Testing and CI Gates
- Unit tests:
- Service/domain tests:
- API integration tests:
- Authorization matrix tests:
- Temporal tests:
- Contract compatibility tests (OpenAPI, `vw_*`, events):
- Architecture boundary checks:

## 15) Delivery Plan
- Milestone 1 (foundation):
- Milestone 2 (core lifecycle):
- Milestone 3 (integrations and hardening):
- Cutover/migration considerations:
- Known risks and mitigations:

## 16) Open Decisions
- Decision:
- Owner:
- Due date:
- Risk if unresolved:

## Approval Checklist
- [ ] Domain owner assigned
- [ ] Boundaries approved
- [ ] Lifecycle/state machine approved
- [ ] API contracts reviewed
- [ ] Policy decisions and reason codes reviewed
- [ ] Async/event contracts reviewed
- [ ] Reference data ownership approved
- [ ] NFR tier and SLOs approved
- [ ] Test plan approved
- [ ] CI enforcement plan approved
