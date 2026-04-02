# Shared Semantic Kernel (v1)

**Status:** Draft for review  
**Purpose:** define canonical cross-context business terms, identifiers, and time/unit semantics used across the ERP platform.

## Why This Exists
- Prevent semantic drift between bounded contexts.
- Keep APIs, `vw_*` contracts, and events aligned on shared meaning.
- Reduce integration ambiguity when multiple teams build in parallel.

## Rules of Use
- This kernel is intentionally small and additive.
- Terms in this document are canonical when referenced across bounded contexts.
- If a context needs a different meaning, it must use a different term name.

## Canonical Terms (v1)

| Term | Canonical meaning | System owner |
|---|---|---|
| `tenant` | Isolated customer partition for all business data and policy/config behavior. | Platform |
| `subject` | Authenticated actor (`sub`) making a request or causing an async action. | Platform/Auth |
| `employee` | Active or inactive workforce record representing a person employed by the tenant. | Workforce Core |
| `candidate` | Pre-join person in recruitment workflow; not yet an employee record. | Talent Acquisition |
| `client` | External company account shared across CRM and Delivery processes. | Accounts |
| `business_unit` | Optional client sub-organization used for account planning and delivery context. | Accounts |
| `project` | Consulting engagement tracked for management-level delivery oversight. | Project Delivery Oversight |
| `opportunity` | Pre-project commercial/sales entity in CRM pipeline. | Sales and CRM |
| `allocation` | Staffing assignment of employee capacity to project/demand. | Staffing and Allocation |
| `timesheet` | Periodic declaration of time entries subject to workflow states. | Time, Leave, and Work Policy |
| `leave_request` | Workflow entity requesting employee leave/WFH/comp-off decision. | Time, Leave, and Work Policy |
| `reimbursement` | Employee claim for expense repayment with workflow lifecycle. | Billing Inputs and Finance Operations |
| `contract` | Legal agreement metadata record (SOW/NDA/etc.) with status lifecycle. | Legal and Compliance |
| `asset_assignment` | Assignment of company asset custody to a workforce identity. | Assets and Workplace Operations |
| `performance_cycle` | Formal, periodic performance evaluation window with fixed lifecycle. | Performance Management |
| `engagement_program` | Organization-level participation initiative (survey, outreach, hackathon, etc.). | Employee Engagement |

## Alias and Ambiguity Guardrails
- `associate`, `consultant`, or `team_member` must not replace `employee` in cross-context APIs/events.
- `deal` must not replace `opportunity` in shared contracts.
- `engagement` is reserved for engagement-program meaning; do not use it as synonym for project.
- `review` must be qualified (`performance_cycle_review`) in cross-context contracts.

## Identifier and Reference Rules
- Every business record has a stable context-owned identifier and `tenant_id`.
- Cross-context references must use owner-context identifiers; consumer-generated surrogate references are not canonical.
- IDs are immutable once issued.
- External tool references (for example Jira keys) are integration attributes and must not replace canonical IDs.

## Required Cross-Context Reference Keys (v1)
- `employee_id` is owned by Workforce Core and reused by other contexts.
- `client_id` is owned by Accounts and reused by Sales, Delivery, and downstream contexts.
- `business_unit_id` is owned by Accounts and is optional in downstream references.
- `project_id` is owned by Project Delivery Oversight and reused by Staffing, Time, and Billing contexts.
- `opportunity_id` is owned by Sales and CRM and reused by downstream conversion/handoff flows.
- `candidate_id` is owned by Talent Acquisition and used until onboarding creates/links `employee_id`.

## Lifecycle Vocabulary (Shared)
- Shared lifecycle labels allowed across contexts where applicable:
  - `draft`
  - `submitted`
  - `approved`
  - `rejected`
  - `cancelled`
- Contexts may add lifecycle states, but shared labels must preserve shared meaning.

## Relationship Semantics
- `manager_id` means formal people-reporting manager from Workforce Core hierarchy.
- Staffing or project roles (for example allocation owner, delivery lead, interviewer) must use role-specific field names and must not overload `manager_id`.
- Ownership vs assignment must be explicit:
  - `owner_id`: accountable party
  - `assignee_id`: execution party

## Time Semantics
- All timestamps are stored and transmitted in UTC.
- Business-period calculations use tenant-configured business timezone.
- Week/period boundaries for timesheets and similar workflows are tenant-configurable and centrally resolved through tenant config.
- API contracts must distinguish:
  - instant timestamp fields (`*_at`)
  - date-only fields (`*_date`)

## Unit and Money Semantics
- Effort duration is canonicalized in minutes for storage and contract exchange.
- Display-level hour formatting is presentation concern only.
- Monetary values must carry ISO currency code and use fixed-precision decimal semantics.
- Exchange-rate policy, when needed, must be explicit and versioned per financial process.

## Event Naming Semantics
- Event names follow `<context>.<entity>.<past_tense_action>`.
- Examples:
  - `time.timesheet.submitted`
  - `staffing.allocation.assigned`
  - `delivery.project.risk_changed`
- Event payloads must use canonical term names from this kernel.

## Cross-Context Consumption Rules
- Read joins across contexts use published `vw_*` contracts only.
- Services do not call other services on read paths.
- Shared term fields in `vw_*` and event payloads must match canonical names from this document.

## Change Management
- Kernel changes are additive by default.
- Term rename/redefinition is breaking and requires explicit versioned migration plan.
- New shared terms must declare owner context and collision check against existing terms.

## Open Items (v1)
1. Final canonical identifier format policy (UUIDv7/ULID/etc.) is not yet standardized.
2. Monetary precision scale by currency and rounding policy needs finance-domain finalization.
