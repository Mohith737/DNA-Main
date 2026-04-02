# Architecture Decision Backlog

**Purpose:** sequence the remaining architecture decisions before broad ERP implementation starts.

## Usage
- Each decision must produce a short, versioned artifact in `docs/architecture/`.
- Engineering starts a domain only after dependent decisions are marked done.
- CI guardrails are added as each decision is finalized so standards are enforced, not advisory.

## Sequenced Decisions

## 1) Full ERP Bounded Context Map
- Goal: define ownership and hard boundaries for every major business domain.
- Output:
  - bounded contexts list
  - ownership per context
  - upstream/downstream dependencies
  - cross-context interface summary (`vw_*`, events, API reads)
- Done when:
  - each major module is mapped to exactly one owning context
  - no context is both producer and consumer through private tables

## 2) Shared Semantic Kernel
- Goal: define canonical cross-context business terms and identifiers.
- Output:
  - glossary of shared entities (`employee`, `engagement`, `project`, etc.)
  - identifier rules (global id vs context-local id)
  - time semantics (timezone, period boundaries)
- Done when:
  - shared terms are unambiguous and reused by API/event/view contracts

## 3) Global Reference Data Strategy
- Goal: avoid duplicate truth for shared reference data.
- Output:
  - ownership map for org, role/band, skill taxonomy, geo/calendar, and similar reference sets
  - tenant override model
  - change propagation model
- Done when:
  - each shared reference set has one owner and one consumption path

## 4) Lifecycle and State Machine Standard
- Goal: standardize how lifecycle-heavy modules express workflow behavior.
- Output:
  - required state machine spec format
  - transition guard and authorization rules
  - escalation/timeout conventions
- Done when:
  - every lifecycle domain can be specified without hidden transitions in service code

## 5) Contract Governance (API + `vw_*`)
- Goal: prevent breaking changes across teams.
- Output:
  - compatibility rules
  - versioning/deprecation process
  - contract owner and review gates
- Done when:
  - change classes are clearly split into additive vs breaking with mandatory handling paths

## 6) Event Taxonomy and Envelope
- Goal: align async integrations and replay behavior across contexts.
- Output:
  - event naming/versioning rules
  - standard envelope (correlation, causation, actor, tenant, occurred_at)
  - replay/idempotency guarantees
- Done when:
  - all outbox events can be validated against one envelope contract

## 7) Tenant Configuration Model
- Goal: formalize tenant-specific variability without code branching drift.
- Output:
  - typed tenant config model
  - precedence rules (platform default vs tenant override)
  - audit/change controls
- Done when:
  - policy, feature, and workflow toggles share one configuration mechanism

## 8) Data Classification and Retention
- Goal: set protection and lifecycle controls by data class.
- Output:
  - data classification matrix
  - retention and deletion rules
  - legal hold and break-glass controls
- Done when:
  - each domain data category maps to a class with explicit controls

## 9) Reliability Tiers and NFR Targets
- Goal: set explicit operational targets by domain criticality.
- Output:
  - tier model for APIs and workflows
  - SLO/SLI targets, RTO/RPO targets
  - scale assumptions
- Done when:
  - every domain is assigned a tier with measurable objectives

## 10) Cross-Context API Composition Rules
- Goal: prevent ad hoc coupling from UI/reporting composition.
- Output:
  - allowed composition patterns for reads
  - anti-pattern list
  - ownership of composed read models
- Done when:
  - read composition can be implemented without private-table joins or service-to-service read chaining

## 11) Architecture CI Guardrails
- Goal: enforce all architecture decisions continuously.
- Output:
  - mandatory checks per decision area
  - pass/fail criteria in CI
- Done when:
  - boundary and contract violations fail CI by default

## 12) Architecture Decision Governance
- Goal: control architecture drift as team count and parallel work increase.
- Output:
  - ADR process
  - approval owners by decision class
  - review cadence
- Done when:
  - architecture changes have explicit ownership, traceability, and rollback path

## Suggested First Milestone
- Complete decisions 1, 3, 4, and 5 first.
- Then lock 6 and 7 before large cross-domain implementation begins.

## Reference Domain Open Decisions (Time/Timesheets)
- Decision: authoritative retention period for approved timesheets.
  - Target date: March 24, 2026
  - Blocked components: archival/deletion policy implementation
- Decision: default reopen window and tenant override bounds for approved timesheets.
  - Target date: March 20, 2026
  - Blocked components: reopen transition guard finalization
- Decision: mandatory field set for `vw_time_timesheet_entry_rollup_v1`.
  - Target date: March 21, 2026
  - Blocked components: downstream billing/read contract stabilization
