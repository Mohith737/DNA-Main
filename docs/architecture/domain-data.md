# Domain Model and Data Boundaries

## Bounded Context Ownership
- Each domain owns its write tables, service logic, and API resources.
- Domains do not read each other's private tables directly.

## Tenant Partitioning Model
- Single shared PostgreSQL database.
- Every business table includes non-null `tenant_id`.
- SQLAlchemy query layer must automatically inject tenant predicates for reads and writes.
- All create/update paths must set `tenant_id` from validated request context.

## Cross-Domain Read Contracts
- Public interface between domains is SQL views named `vw_*`.
- Views are owned by the source domain.
- Alembic migrations define and evolve views.
- Cross-domain read joins are allowed only through published `vw_*` interfaces.
- Read paths must not call another domain service to compose list/object views.
- When policy fact loading requires cross-domain data, it follows the same rule: use local domain tables and published `vw_*` contracts only.
- Compatibility rules for views:
  - additive columns allowed
  - breaking column removals/type changes are not allowed in-place
  - breaking changes require a new view contract version/name

## Transaction Boundaries
- Single request writes are atomic in one DB transaction.
- Multi-domain workflows rely on outbox + Temporal orchestration, not distributed transactions.

## Core HRMS Domains
- `accounts`
- `workforce_core`
- `sales_crm`
- `project_delivery_oversight`
- `staffing_allocation`
- `time_leave`
- `billing_inputs_finops`
- `legal_compliance`

## Migration Policy
- Alembic history is linear.
- Migration scripts are authoritative for schema and view contracts.
