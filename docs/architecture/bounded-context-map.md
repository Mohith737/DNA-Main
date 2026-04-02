# Full ERP Bounded Context Map (v1)

**Status:** Approved baseline (March 10, 2026)  
**Purpose:** define ownership boundaries and integration contracts for DNA as a full ERP platform for consulting organizations.

## Scope and Principles
- Each bounded context owns its write models, business rules, services, and API resources.
- Cross-context reads use published `vw_*` contracts only.
- Cross-context process orchestration uses outbox + Temporal events/workflows.
- Direct reads from another context's private tables are not allowed.
- Horizontal capabilities (documents, comments, links, audit) are platform features used by domains and do not own domain business meaning.

## Proposed Bounded Contexts

## 1) Accounts
- Owns: client master records, client business units (optional), and account-level descriptive context used across CRM and Delivery.
- Key modules mapped: client directory, optional business-unit structure, and account descriptions.
- Publishes likely views:
  - `vw_accounts_client_v1`
  - `vw_accounts_business_unit_v1`
  - `vw_accounts_client_directory_v1`

## 2) Workforce Core
- Owns: employee profile, employment identity, manager/reporting links, and baseline skills profile.
- Publishes likely views:
  - `vw_workforce_employee_v1`
  - `vw_workforce_reporting_v1`

## 3) Talent Acquisition
- Owns: job postings, candidates, interview process, panel/feedback, referrals, offer preparation.
- Key modules mapped: ATS and candidate lifecycle pre-join.
- Publishes likely views:
  - `vw_ta_candidate_v1`
  - `vw_ta_requisition_v1`
  - `vw_ta_offer_v1`

## 4) Onboarding and Offboarding
- Owns: joiner checklist workflows, onboarding task lifecycle, resignation and exit workflow lifecycle.
- Key modules mapped: employee onboarding, employee offboarding.
- Publishes likely views:
  - `vw_people_mobility_onboarding_status_v1`
  - `vw_people_mobility_offboarding_status_v1`

## 5) Skills and Learning
- Owns: capability taxonomy, certifications, courses, development plans.
- Key modules mapped: learning and development.
- Publishes likely views:
  - `vw_learning_capability_profile_v1`
  - `vw_learning_certification_status_v1`

## 5.1) Talent Group
- Owns: talent group operating model, workforce capability strategy, center-of-excellence operating artifacts, and skill-development program design directives for workforce segments.
- Key modules mapped: talent groups.
- Notes: this context does not replace execution ownership in Skills and Learning; it defines strategy and capability direction that downstream learning programs implement.
- Publishes likely views:
  - `vw_talent_group_strategy_v1`
  - `vw_talent_group_capability_signal_v1`

## 5.2) Boot41
- Owns: Boot41 specialized training program lifecycle for fresh graduates (typically 2+ months), including cohort setup, curriculum, assessments, mentor assignment, and graduation/readiness outcomes.
- Key modules mapped: Boot41.
- Publishes likely views:
  - `vw_boot41_cohort_status_v1`
  - `vw_boot41_readiness_signal_v1`

## 6) Performance Management
- Owns: formal periodic performance processes, goal plans/OKRs, self and manager assessments, review cycle state.
- Key modules mapped: round table/performance evaluation, career roadmap and formal review workflows.
- Publishes likely views:
  - `vw_performance_cycle_status_v1`
  - `vw_performance_goal_progress_v1`

## 7) Employee Engagement
- Owns: engagement programs, team initiatives, hackathons/competitions, outreach campaigns, pulse/survey programs.
- Key modules mapped: engagement, outreach, polls/surveys/pulse, recognition programs.
- Publishes likely views:
  - `vw_engagement_program_status_v1`
  - `vw_engagement_signal_v1`

## 8) Time, Leave, and Work Policy
- Owns: timesheet lifecycle, leave/WFH/comp-off requests, holiday calendars.
- Key modules mapped: timesheets, leave management, WFH, holiday calendar, comp off.
- Publishes likely views:
  - `vw_time_timesheet_status_v1`
  - `vw_time_leave_balance_v1`
  - `vw_time_holiday_calendar_v1`

## 9) Staffing and Allocation
- Owns: pod allocation, demand/supply matching, bench signals, staffing lifecycle.
- Key modules mapped: allocations and staffing lifecycle parts of project onboarding/rotation.
- Publishes likely views:
  - `vw_staffing_allocation_v1`
  - `vw_staffing_supply_demand_v1`

## 10) Project Delivery Oversight
- Owns: management-level project health tracking for consulting leadership (risk/status/escalation perspective).
- Key modules mapped: project lifecycle oversight, leadership status reports, escalations, management interventions, manager 1:1s.
- Notes: this context is intentionally not a client deliverable task tracker and is not a replacement for client tools such as Jira.
- Integration note: manager 1:1 outcomes/events may be consumed by Performance Management through published events/contracts.
- Publishes likely views:
  - `vw_delivery_project_health_v1`
  - `vw_delivery_management_signal_v1`

## 11) Sales and CRM
- Owns: sales pipeline, opportunity lifecycle, contact/stakeholder CRM records and relationship context, rate cards, commercial model metadata (fixed/pod/T&M).
- Key modules mapped: sales pipeline, contacts/stakeholders, and commercial setup.
- Publishes likely views:
  - `vw_sales_opportunity_v1`
  - `vw_sales_rate_card_v1`

## 12) Billing Inputs and Finance Operations
- Owns: billable time/expense inputs, reimbursement submissions, payable status for internal reimbursements.
- Key modules mapped: billing inputs, reimbursements.
- Publishes likely views:
  - `vw_finops_billable_input_v1`
  - `vw_finops_reimbursement_status_v1`

## 13) Legal and Compliance
- Owns: SOW/NDA/contracts metadata, legal obligation statuses, compliance workflow markers.
- Key modules mapped: legal docs/contracts and compliance controls.
- Publishes likely views:
  - `vw_legal_contract_status_v1`
  - `vw_compliance_obligation_status_v1`

## 14) Assets and Workplace Operations
- Owns: asset inventory, assignment/return lifecycle, custody history.
- Key modules mapped: assets tracking.
- Publishes likely views:
  - `vw_ops_asset_assignment_v1`

## 15) Employee Self Service
- Owns: employee-facing request and access workflows that are not owned by another business context.
- Key modules mapped: self-service request experiences and status tracking.
- Notes: document business ownership remains with source domains; self-service only exposes domain-owned artifacts. Employee notification preference intent is also owned here.
- Publishes likely views:
  - `vw_ess_request_status_v1`

## Explicitly Out of Scope (Current Phase)
- Compensation and Benefits as a standalone bounded context.

## Horizontal Platform Capabilities (Not Bounded Contexts)
- Document capability: storage/versioning/access primitives; domain ownership of document meaning and lifecycle remains in each bounded context.
- Threaded comments capability: reusable conversation primitives attached to domain entities.
- Links/references capability: cross-entity linking primitives without transferring ownership.
- Audit log capability: immutable audit recording primitives used by all domains.
- Notification delivery capability: channel delivery primitives (email/in-app/webhook), provider integration, retries, and delivery status; domain ownership of notification business triggers remains in each bounded context.
- Tenant policy/config capability: minimal multi-tenant runtime contract used by all domains.
  - `TenantConfigService`: typed config lookup by `tenant_id`.
  - `TenantPolicyResolver`: resolve tenant-specific `PolicyEngine` implementation.
  - Typed feature/policy keys with defaults and tenant overrides.
  - Precedence: platform default -> tenant override.
  - Fail-safe behavior: missing config falls back to defaults; unresolved tenant policy engine fails closed.
  - Audit trail: all tenant config changes are immutable and attributable.
  - Non-goals for current phase: dynamic policy authoring UI, per-tenant plugin runtime, arbitrary scriptable policy execution.

## Cross-Context Dependency Shape (High-Level)
- Accounts is foundational for client identity and read by CRM and Delivery through `vw_accounts_*` views.
- Workforce Core is foundational for employee identity and read by most contexts through `vw_workforce_*` views.
- Accounts feeds Sales and CRM plus Project Delivery Oversight through published `vw_accounts_*` views.
- Sales and CRM feeds Project Delivery Oversight and Billing Inputs through published views/events.
- Project Delivery Oversight and Staffing are peer contexts integrated through allocation and risk signals.
- Time/Leave and Delivery Oversight feed Billing Inputs and Finance Operations.
- Talent Acquisition feeds Onboarding; Onboarding feeds Workforce Core activation states.
- Legal/Compliance overlays constraints across Sales, Delivery, and Workforce lifecycle.
- Employee Self Service composes domain-owned data through published contracts and does not redefine domain ownership.

## Context Mapping from Current Module List
- ATS, candidate workflow -> Talent Acquisition
- Candidate MCP -> Talent Acquisition
- Day 1-30 onboarding, resignations/exit -> Onboarding and Offboarding
- Skills/certifications/courses -> Skills and Learning
- Talent group strategy and center-of-excellence operations -> Talent Group
- Boot41 specialized fresh-graduate program -> Boot41
- Org chart, departments -> Workforce Core
- Clients and business units -> Accounts
- Leave/WFH/holiday/comp-off/timesheets -> Time, Leave, and Work Policy
- Pod allocation and demand/supply -> Staffing and Allocation
- Project lifecycle oversight, escalation tracking, manager 1:1 -> Project Delivery Oversight
- Pipeline/rate cards/project commercial model -> Sales and CRM
- SOW/NDA/contracts -> Legal and Compliance
- Reimbursements and billable inputs -> Billing Inputs and Finance Operations
- Formal reviews/OKRs/career roadmap -> Performance Management
- Programs, surveys, outreach, hackathons, awards, achievements/events -> Employee Engagement
- Assets -> Assets and Workplace Operations
- Employee self-service -> Employee Self Service
- Documents/comments/links/audit/notification delivery -> horizontal platform capabilities (domain-owned meaning)
- Employee notification preferences -> Employee Self Service

## Module-to-Context Ownership Matrix

| Module / Capability | Owning context |
|---|---|
| ATS (job postings, candidates, interviews, panels, feedback, referrals, offers) | Talent Acquisition |
| Candidate MCP | Talent Acquisition |
| Employee onboarding (day 1-30 checklists, onboarding workflow) | Onboarding and Offboarding |
| Employee offboarding (resignation, exit interviews/workflow) | Onboarding and Offboarding |
| Skills, certifications, courses | Skills and Learning |
| Talent group strategy and center-of-excellence operations | Talent Group |
| Boot41 specialized training program (cohort, curriculum, assessments, mentors, readiness) | Boot41 |
| Client master and optional business units | Accounts |
| Org chart, departments, reporting hierarchy | Workforce Core |
| Timesheet lifecycle | Time, Leave, and Work Policy |
| Leave/WFH/holiday calendars/comp-off | Time, Leave, and Work Policy |
| Pod allocation and demand-supply matching | Staffing and Allocation |
| Project lifecycle oversight, status reports, escalations | Project Delivery Oversight |
| Manager 1:1 | Project Delivery Oversight |
| Performance reviews, self/manager assessments, goals/OKRs, career roadmap | Performance Management |
| Employee engagement programs, polls/surveys/pulse, outreach, competitions, awards, achievements/events | Employee Engagement |
| Sales pipeline, contacts/stakeholders, rate cards, project commercial model (fixed/pod/T&M) | Sales and CRM |
| Reimbursements and billing inputs | Billing Inputs and Finance Operations |
| SOW/NDA/contracts lifecycle and metadata | Legal and Compliance |
| Asset tracking lifecycle | Assets and Workplace Operations |
| Employee self-service request surfaces | Employee Self Service |

## Implementation Note
- Use the domain blueprint template for each context before implementation:
  - `docs/architecture/domain-blueprint-template.md`
