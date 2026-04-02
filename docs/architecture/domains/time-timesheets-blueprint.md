# Time Domain Blueprint (Reference: Timesheets)

**Status:** Draft for implementation start
**Bounded context:** Time, Leave, and Work Policy (timesheet reference scope)
**Purpose:** establish the canonical reference implementation blueprint that future DNA domains can copy.

## 1) Domain Identity
- Domain name: Time, Leave, and Work Policy (timesheet-focused reference slice)
- Business purpose: Capture weekly time declarations against projects and enforce submission/approval workflow with tenant-safe policy controls. Produce trustworthy billing, staffing, and operational signals while preserving auditability and idempotent write behavior.
- Domain owner: Platform Apps team (TBD accountable owner)
- Upstream contexts: Workforce Core, Staffing and Allocation, Sales and CRM (project metadata/rate context), Employee Self Service (notification preferences)
- Downstream contexts: Billing Inputs and Finance Operations, Project Delivery Oversight, Employee Self Service
- In-scope capabilities: timesheet entries, weekly rollup, submission workflow, approval/rejection, revision loop, policy-enforced reads/writes, outbox/audit events, notification intents, published read views
- Explicit out-of-scope capabilities: leave/WFH/comp-off implementations, payroll calculation, invoice generation

## 2) Ubiquitous Language
- Canonical terms used by this domain:
  - timesheet_week: tenant-defined weekly period used for workflow boundaries
  - timesheet: weekly declaration container per employee
  - timesheet_entry: daily project-level time record within a timesheet
  - submitter: employee submitting a timesheet
  - reviewer: manager/approver role for workflow decisions
  - approval decision: approve/reject outcome with reason
- Terms imported from shared semantic kernel: `tenant_id`, `subject`, `project`, `allocation`, `timesheet`, `idempotency_key`, `correlation_id`
- Terms intentionally different from neighboring domains:
  - billable_hours is an input signal here, not finance truth
  - approval is workflow approval only; not legal/contract approval

## 3) Ownership and Boundaries
- Write-owned entities/tables:
  - `time_timesheets`
  - `time_timesheet_entries`
  - `time_timesheet_decisions`
  - `time_timesheet_submission_history`
- Read-owned API resources:
  - `/api/v1/timesheets`
  - `/api/v1/timesheets/{id}`
  - `/api/v1/timesheets/{id}/entries`
  - `/api/v1/timesheets/{id}/submit`
  - `/api/v1/timesheets/{id}/approve`
  - `/api/v1/timesheets/{id}/reject`
- External data consumed:
  - employee identity/manager chain from Workforce Core published views
  - project allocation context from Staffing published views
  - tenant period config via TenantConfigService
- Allowed cross-context reads (`vw_*` only):
  - `vw_workforce_employee_v1`
  - `vw_workforce_reporting_v1`
  - `vw_staffing_allocation_v1`
- Prohibited dependencies:
  - direct reads from private tables owned by other contexts
  - direct service calls into other contexts during read paths

## 4) Data Model
- Core entities and identifiers:
  - Timesheet: `timesheet_id` (UUID), unique on (`tenant_id`, `employee_id`, `week_start`)
  - TimesheetEntry: `entry_id` (UUID), unique on (`timesheet_id`, `work_date`, `project_id`)
  - TimesheetDecision: `decision_id` (UUID), append-only decision trail
- Required foreign references:
  - `employee_id` (Workforce)
  - `project_id` (Staffing/Delivery shared reference)
  - `reviewer_employee_id` (Workforce)
- Tenant partitioning details:
  - `tenant_id` required on all write tables and views
  - all queries must include automatic tenant predicate injection
  - service methods reject missing/mismatched request tenant context
- Audit and immutable history:
  - immutable decision history rows
  - immutable submission-history rows (who/when/correlation)
- Data classification:
  - employee operational data; manager feedback text is sensitive internal data
- Retention/deletion policy:
  - soft-delete not allowed for submitted/approved timesheets
  - corrections via revision workflow only
  - retention policy TBD by compliance domain

## 5) State Machines and Lifecycles
- Lifecycle entities: Timesheet
- States: `draft`, `submitted`, `approved`, `rejected`, `reopened`
- Allowed transitions:
  - `draft -> submitted`
  - `submitted -> approved`
  - `submitted -> rejected`
  - `rejected -> submitted`
  - `approved -> reopened` (policy + temporal guard)
  - `reopened -> submitted`
- Transition guards:
  - submit requires at least one entry and non-negative hours
  - daily hours per employee capped by tenant policy
  - approve/reject requires reviewer authority and open review window
  - reopen requires reason and allowed correction window
- Authorization checks per transition:
  - submit: actor is owner or delegated submitter
  - approve/reject: actor has reviewer action permission
  - reopen: actor has elevated correction permission
- Timeout/escalation behavior:
  - unsubmitted timesheets past cutoff trigger reminder/escalation workflow
- Cancellation/reopen rules:
  - no direct cancel after submission; use reject/reopen flow
- Idempotency requirements:
  - all state-changing endpoints require `Idempotency-Key`
  - same key + different payload returns conflict problem details

## 6) API Contract Plan
- API resources and endpoints (`/api/v1/...`):
  - `GET /timesheets` (cursor list)
  - `POST /timesheets`
  - `GET /timesheets/{id}`
  - `PATCH /timesheets/{id}`
  - `POST /timesheets/{id}/entries`
  - `PATCH /timesheets/{id}/entries/{entry_id}`
  - `DELETE /timesheets/{id}/entries/{entry_id}`
  - `POST /timesheets/{id}/submit`
  - `POST /timesheets/{id}/approve`
  - `POST /timesheets/{id}/reject`
  - `POST /timesheets/{id}/reopen`
- Command/query DTO list:
  - `CreateTimesheetRequest/Response`
  - `UpsertTimesheetEntryRequest/Response`
  - `SubmitTimesheetRequest/Response`
  - `ApproveTimesheetRequest/Response`
  - `RejectTimesheetRequest/Response`
  - `ReopenTimesheetRequest/Response`
  - `ListTimesheetsQuery/Page`
- Cursor-pagination list endpoints: `GET /timesheets`
- Filtering/sorting allowlists:
  - filters: `employee_id`, `week_start`, `status`, `project_id`
  - sort: `week_start`, `updated_at`
- Mutation idempotency-key behavior:
  - key scoped by (`tenant_id`, `route_signature`, `subject_id`)
- RFC7807 errors and remediation hints:
  - `TIME-400-INVALID_TRANSITION`
  - `TIME-403-POLICY_DENIED`
  - `TIME-409-IDEMPOTENCY_CONFLICT`
  - `TIME-422-VALIDATION_FAILED`
  - `TIME-404-TIMESHEET_NOT_FOUND`
- Backward compatibility:
  - additive fields only for response DTOs/events/views
  - deprecations announced one minor release ahead

## 7) Authorization and Policy
- Decision points:
  - action: create/submit/approve/reject/reopen/edit-entry
  - read-one: get timesheet
  - read-many: list timesheets with view filter
- Fact-loading requirements:
  - actor role claims, employee-reporting relation, timesheet ownership, state, period window
- Authorization request DTOs:
  - `TimeActionAuthzRequest`
  - `TimeReadOneAuthzRequest`
  - `TimeReadManyAuthzRequest`
- `reason_code` values:
  - `TIME_POLICY_OWNER_ONLY`
  - `TIME_POLICY_REVIEWER_REQUIRED`
  - `TIME_POLICY_PERIOD_LOCKED`
  - `TIME_POLICY_REOPEN_WINDOW_EXPIRED`
- `filter_spec` / `view_scope` behavior:
  - read-many returns policy filter for subordinate-only scope where applicable
- Fail-closed handling:
  - unresolved tenant policy resolver or invalid policy response denies request

## 8) Async and Events
- Outbox events emitted:
  - `time.timesheet.submitted.v1`
  - `time.timesheet.approved.v1`
  - `time.timesheet.rejected.v1`
  - `time.timesheet.reopened.v1`
  - `time.timesheet.reminder_due.v1`
- Event schema versions: start at `v1`, additive evolution only
- Temporal workflows/activities:
  - workflow: `TimesheetReminderAndEscalationWorkflow`
  - activities: `SendReminder`, `EscalateMissingSubmission`, `MarkReminderOutcome`
- Retry/backoff/dead-letter:
  - bounded exponential backoff per activity; poison events routed to DLQ handling task
- Replay/idempotency handling:
  - workflow input includes deterministic event id and tenant key
  - activities use idempotent write keys

## 9) Cross-Context Contracts
- Published `vw_*` contracts:
  - `vw_time_timesheet_status_v1`
  - `vw_time_timesheet_entry_rollup_v1`
- Published event contracts:
  - the `time.timesheet.*.v1` outbox event set
- Consumed `vw_*` contracts:
  - `vw_workforce_employee_v1`
  - `vw_workforce_reporting_v1`
  - `vw_staffing_allocation_v1`
- Consumed event contracts: none in first cut (pull model via views)
- Contract versioning plan:
  - add `*_v2` views/events when needed; keep v1 until consumers migrate
- Breaking-change path:
  - dual-publish + backfill + consumer migration window

## 10) Reference Data
- Reference sets owned by this domain:
  - timesheet status catalog
  - rejection reason catalog
- Tenant-scoped provisioning:
  - default status catalog global
  - rejection reasons can be tenant-overridden
- Append/deactivate rules:
  - semantic changes are append + deactivate old values
- Allowed non-semantic edits:
  - label/description text corrections only
- Consumer access contracts:
  - `vw_time_status_ref_v1`

## 11) Notification and Document Integration
- Notification triggers owned by domain:
  - submission confirmation
  - approval/rejection decision
  - missing submission reminder
- Notification preference checks:
  - channel eligibility resolved via ESS preference contract before dispatch
- Document ownership semantics:
  - supporting attachments belong to timesheet aggregate; binary storage delegated to document capability
- Document integration points:
  - document reference ids attached via typed metadata, not raw provider links

## 12) Observability and Operations
- Required logs:
  - `tenant_id`, `timesheet_id`, `actor_id`, `correlation_id`, `idempotency_key`, `state_from`, `state_to`, `policy_reason`
- Metrics:
  - submission rate, approval latency, rejection ratio, idempotency-conflict count, policy-deny count
- Traces:
  - end-to-end trace from API mutation through outbox relay and Temporal activities
- Runbooks:
  - idempotency key conflicts
  - stuck workflow/escalation replay
  - policy resolver failure-closed incidents
- Dashboards/alerts:
  - approval backlog SLA breach
  - reminder workflow failure rate

## 13) Reliability and NFR Tier
- Reliability tier: Tier 1 (business-critical billing input)
- API SLO/SLI: 99.9% successful non-4xx responses on core read/write endpoints
- Workflow SLO/SLI: 99% reminder workflows completed within 30 minutes of schedule
- RTO/RPO: RTO 2 hours, RPO 15 minutes
- Scale assumptions:
  - up to 50k active employees across tenants
  - periodic weekly traffic spikes
- Load/failure test requirements:
  - weekly cutoff spike test
  - concurrent idempotent submit test
  - policy-engine failure simulation

## 14) Testing and CI Gates
- Unit tests: value objects, transition guards, validation rules
- Service/domain tests: integration-first service tests with fake doubles (clock/notifier/policy)
- API integration tests: authn/authz/idempotency/problem details and cursor pagination
- Authorization matrix tests: owner/reviewer/admin/delegate scenarios by tenant
- Temporal tests: deterministic workflow and retry behavior
- Contract compatibility tests:
  - OpenAPI snapshot guard
  - `vw_time_*` schema compatibility tests
  - event schema compatibility tests
- Architecture boundary checks:
  - verify API layer avoids direct DB access
  - verify cross-context reads only via published views

## 15) Delivery Plan
- Milestone 1 (foundation): blueprint + test harness + tenant/context/idempotency/policy infra
- Milestone 2 (core lifecycle): full timesheet state machine + API contracts + audit/outbox
- Milestone 3 (integrations/hardening): Temporal + notifications + read contracts + E2E + playbook
- Cutover/migration considerations:
  - existing timesheet table migration and status normalization may be required
- Known risks and mitigations:
  - policy ambiguity: lock `reason_code` catalog early
  - tenant-config drift: immutable config audit + default fallback
  - async duplication: enforce idempotent event/activity keys

## 16) Open Decisions
- Decision: authoritative retention period for approved timesheets
  - Owner: Compliance context owner (TBD)
  - Due date: March 24, 2026
  - Risk if unresolved: inconsistent archival/deletion behavior
- Decision: reopen window default policy and tenant override bounds
  - Owner: Product + Policy owners (TBD)
  - Due date: March 20, 2026
  - Risk if unresolved: approval correction ambiguity
- Decision: required fields for billing-rollup view v1
  - Owner: Finance Operations owner (TBD)
  - Due date: March 21, 2026
  - Risk if unresolved: contract churn in downstream billing pipeline

## Approval Checklist
- [ ] Domain owner assigned
- [x] Boundaries approved
- [x] Lifecycle/state machine approved
- [x] API contracts reviewed
- [x] Policy decisions and reason codes reviewed
- [x] Async/event contracts reviewed
- [x] Reference data ownership approved
- [x] NFR tier and SLOs approved
- [x] Test plan approved
- [ ] CI enforcement plan approved
