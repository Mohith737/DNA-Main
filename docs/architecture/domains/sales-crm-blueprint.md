# Sales and CRM Domain Blueprint

**Status:** Draft
**Bounded context:** Sales and CRM
**Purpose:** define CRM ownership boundaries and explicit dependency on Accounts (`client_id`, optional `business_unit_id`).

## 1) Domain Identity
- Domain name: Sales and CRM
- Business purpose: Manage commercial pipeline and relationship workflows from opportunity discovery through handoff. CRM is the system of record for opportunities and contacts/stakeholders.
- Domain owner: Platform Apps team (TBD owner)
- Upstream contexts: Accounts, Workforce Core
- Downstream contexts: Project Delivery Oversight, Billing Inputs and Finance Operations
- In-scope capabilities: opportunities, contacts/stakeholders, opportunity stages, account relationship metadata, pipeline reporting contracts
- Out-of-scope capabilities: client master creation, business-unit taxonomy ownership, project delivery execution

## 2) Ubiquitous Language
- Canonical terms used by this domain:
  - opportunity
  - contact
  - stakeholder_role
  - pipeline_stage
- Imported terms from semantic kernel:
  - client
  - business_unit
  - tenant_id
- Intentional differences from neighboring domains:
  - contact/stakeholder in CRM means relationship actor for sales motion; workforce employee records remain in Workforce Core

## 3) Ownership and Boundaries
- Write-owned entities/tables:
  - `crm_opportunities`
  - `crm_contacts`
  - `crm_opportunity_contacts`
- Read-owned API resources:
  - `/api/v1/opportunities`
  - `/api/v1/contacts`
- External data consumed:
  - Accounts client/business-unit contracts
- Allowed cross-context reads (`vw_*` only):
  - `vw_accounts_client_v1`
  - `vw_accounts_business_unit_v1`
- Prohibited dependencies:
  - direct reads from Accounts private tables
  - CRM writes to Accounts-owned entities

## 4) Data Model
- Core identifiers:
  - `opportunity_id` (CRM-owned)
  - `contact_id` (CRM-owned)
- Required foreign references:
  - `client_id` (required, Accounts-owned)
  - `business_unit_id` (optional, Accounts-owned)
- Tenant partitioning:
  - all CRM write tables include `tenant_id`
  - write and read paths enforce `tenant_id` via request context

## 5) Lifecycle and Rules
- Opportunity states: `draft`, `qualified`, `proposal`, `won`, `lost`, `archived`
- Transition guards:
  - `client_id` must resolve to active record in `vw_accounts_client_v1`
  - if provided, `business_unit_id` must belong to referenced `client_id`
- Idempotency:
  - all opportunity/contact mutations require `Idempotency-Key`

## 6) API Contract Plan
- Core endpoints:
  - `GET /api/v1/opportunities`
  - `POST /api/v1/opportunities`
  - `PATCH /api/v1/opportunities/{id}`
  - `GET /api/v1/contacts`
  - `POST /api/v1/contacts`
- Required payload references:
  - `client_id` required for opportunity create/update
  - `business_unit_id` optional for opportunity create/update

## 7) Cross-Context Contracts
- Published CRM contracts:
  - `vw_sales_opportunity_v1`
  - `vw_sales_contact_v1`
- Consumed Accounts contracts:
  - `vw_accounts_client_v1`
  - `vw_accounts_business_unit_v1`

## 8) Boundary Decision Summary
- Accounts owns client and business-unit identity, descriptions, and lifecycle.
- CRM owns contacts/stakeholders and opportunities.
- CRM references Accounts IDs but does not redefine Accounts ownership semantics.
