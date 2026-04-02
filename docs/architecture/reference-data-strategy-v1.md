# Global Reference Data Strategy (v1)

**Status:** Approved baseline (March 10, 2026)  
**Purpose:** keep reference data operationally simple now while preserving a clean path for tenant-specific expansion.

## Core Direction
- Reference data is tenant-scoped for business domains.
- Onboarding a tenant includes provisioning required reference data sets.
- Localization is out of scope for v1.
- Approval workflow for reference-data changes is out of scope for v1.
- Avoid a central "canonical id + tenant label remapping" model in v1.

## Simplicity-First Model (v1)
- Each domain owns its tenant-scoped reference tables.
- Tenant records are created directly in owner domain tables (no global alias indirection layer).
- Consumer domains access reference data via published owner `vw_*` read contracts.
- Use context-owned immutable ids within each tenant for cross-context references where required.
- Use append-and-deactivate for semantic changes:
  - stable reference `code` values are immutable once used
  - semantic changes require a new row/version and deactivation of the old value
  - hard-delete is disallowed for in-use reference values
  - non-semantic display fixes (for example typo corrections in `name`) are allowed in place with audit.

## Ownership Map (Initial)

| Reference set | Owning context |
|---|---|
| Client and optional business-unit reference sets | Accounts |
| Org units, departments, reporting role attributes, designation/band catalogs | Workforce Core |
| Skill taxonomy, capability taxonomy, certification and course catalogs | Skills and Learning |
| Talent group taxonomy and strategic capability groupings | Talent Group |
| Boot41 curriculum catalog, assessment rubric definitions | Boot41 |
| Leave types, WFH policy types, holiday calendar definitions | Time, Leave, and Work Policy |
| Sales contact/opportunity stage vocabularies, commercial model types, rate-card reference sets | Sales and CRM |
| Contract types, obligation types, legal status vocabularies | Legal and Compliance |
| Technical global sets (timezone, country, currency metadata) | Platform |

## Contract and Evolution Rules
- Cross-context consumption is view-first:
  - owner publishes `vw_<context>_<reference>_v1`
  - consumers never read owner private tables directly
- Additive-only evolution for `vw_*` contracts.
- Breaking schema changes require new view version (`..._v2`) and migration window.
- Reference rows should include:
  - `id`
  - `tenant_id` (for tenant-scoped business reference sets)
  - stable `code`
  - display `name`
  - `is_active`
  - audit fields (`created_at`, `updated_at`, actor metadata where required)

## Tenant Provisioning
- Tenant provisioning workflow must include:
  - creating required reference baselines per owning context
  - validating minimum required sets are present before enabling production traffic
  - recording immutable audit entries for seeded values

## Deferred Decisions (Post-v1)
- Effective-dating model for reference values (needed later for time-phased org/rate/policy changes).
- Centralized cross-tenant tooling for bulk reference-data management.
- Policy for cross-tenant analytics normalization when tenant-specific reference values diverge.
