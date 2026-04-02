# DNA Concepts Reference

## Migrations and Alembic
Alembic tracks schema evolution as versioned migration scripts, so database state can move forward deterministically across dev, test, and prod. In this repo, migrations live under `server/` and are applied via `uv run alembic upgrade head`, with model changes in `app/db/models.py` driving new revisions. Keywords: migration history, autogenerate, upgrade/downgrade, schema drift, revision graph.

## Impersonation and Admin JWTs
Dev-only impersonation issues a normal session cookie for a test user, gated behind `ALLOW_IMPERSONATE=true` and an RS256 admin JWT. Admin endpoints live under `/api/admin/*`, accept only emails in `TEST_USER_DOMAIN`, and return a CSRF token used like any real session. Keywords: RS256, kid, public key registry, dev-only auth bypass, session bootstrap.

## Session Cookies and CSRF
Authentication is session-cookie based; state-changing requests must include `X-CSRF-Token` matching the CSRF cookie. The frontend caches the token in `sessionStorage` and attaches it automatically in `client/src/lib/api.ts`. Keywords: same-site cookies, CSRF double-submit, `credentials: include`, session lifecycle.

## Vite Dev Proxy Configuration
The Vite dev server on `:5173` proxies `/api`, `/auth`, `/health`, `/docs`, and `/openapi.json` to the FastAPI server on `127.0.0.1:8000` to avoid CORS and keep OAuth redirects consistent. This also makes API docs reachable through the frontend origin. Keywords: dev proxy, CORS avoidance, local OAuth redirect, single-origin dev ergonomics.

## OpenAPI Documentation
FastAPI exposes interactive docs at `/docs` and raw schema at `/openapi.json`, both proxied in dev for convenience. The OpenAPI spec is the contract for typed clients and request/response validation. Keywords: schema-first contract, interactive Swagger UI, Pydantic validation, API discoverability.

## SQLite Usage and Inspection
Local dev defaults to SQLite (`DATABASE_URL=sqlite+aiosqlite:///./local.db`), which creates `server/local.db` when you run the backend from `server/`. Use `sqlite3 server/local.db` with `.tables` and `.schema`, or a GUI like DB Browser for SQLite; tests create `server/test.db` via pytest fixtures. Keywords: file-backed DB, aiosqlite, inspection tooling, dev/test isolation.

## Quality Gates: Ruff, Mypy, Import Linter, Prek, ESLint
Backend quality gates include formatting and linting with Ruff, type-checking with MyPy, and dependency rule enforcement with Import Linter; pre-commit hooks are managed with Prek. Frontend quality gates include ESLint, Vitest unit tests, and Playwright E2E tests. Keywords: static analysis, type safety, dependency constraints, pre-commit enforcement.

## Playwright E2E and Page Object Model
Playwright tests live in `client/e2e/` and use a Page Object Model (`e2e/pages/`) to keep selectors and UI actions centralized. Global setup impersonates a test user and stores auth cookies so tests run authenticated. Keywords: POM, storage state, deterministic E2E, UI flow coverage.

## API Integration Tests in This Repo
Backend integration tests use `httpx.AsyncClient` with `ASGITransport` and dependency overrides to hit the FastAPI app in-process. Fixtures create an async SQLite DB, seed data, and impersonate users via the admin JWT to exercise real request validation. Keywords: in-process HTTP, AsyncSession override, fixture-driven DB setup, request-level validation.

## Unit Tests Philosophy: Test Doubles and DI
Where unit tests exist, prefer small test doubles and dependency injection over deep mocking so behavior remains realistic and refactors are safer. FastAPI dependencies and React hooks are the seams for injecting fakes without coupling tests to internals. Keywords: DI seams, test doubles, behavior-focused tests, low brittleness.

## Module Boundaries, Coupling, and Cohesion
The backend enforces strict layering: `app/api` depends on `app/services`, `app/auth`, and `app/core`; `app/services` depends on `app/db` and `app/core`; `app/db` never imports upward. Import Linter codifies these boundaries to keep coupling low and responsibilities cohesive. Keywords: layered architecture, dependency direction, cohesion, import rules.

## Design System: Tokens and Dna* Components
All UI components are wrapped in branded `Dna*` components under `src/design-system/`, with tokens in `design-system/tokens/theme.ts` as the single source of truth. Application code imports from the design system barrel, not `@mui/material` directly. Keywords: token-driven UI, wrapper components, visual consistency, MUI v6 overrides.

## React Component Purity
Pages are thin, containers own data fetching, and components are presentational and stateless wherever possible. This keeps UI reusable, testable, and decoupled from data layers. Keywords: Page-Container-Component, presentational components, separation of concerns.

## React Hooks and Minimal State
Server state lives in React Query, UI state lives in Zustand, and local component state is minimized to transient UI concerns. This prevents duplicated sources of truth and simplifies reactivity. Keywords: server state vs UI state, cache invalidation, derived state minimization.

## Typed API Models and Data Contracts
`client/src/lib/api.ts` defines TypeScript types for API responses and uses a typed `api<T>()` wrapper to enforce contracts. This keeps UI code aligned with backend schemas and reduces runtime parsing errors. Keywords: typed fetch, contract alignment, response shape stability.

## Async SQLAlchemy and Session Lifetime
The backend is async end-to-end; services accept `AsyncSession` and run awaited SQLAlchemy queries. Sessions are scoped to a request, which keeps DB access explicit and testable. Keywords: async ORM, session scope, explicit data access, awaitable queries.

## Service Layer vs API Layer Responsibilities
API routes handle request/response models and auth wiring, while services own business rules, validation, and persistence. This separation keeps HTTP concerns out of core logic and makes services reusable across endpoints. Keywords: orchestration, domain rules, API thinness.

## OAuth Flow and Local Redirects
Google OAuth starts at `/auth/login/google` and returns via `/auth/oauth/callback`, setting the session and CSRF cookies. In dev, the callback is on `http://localhost:5173` to align with the Vite proxy setup. Keywords: OAuth redirect URIs, session establishment, local dev parity.

## Single-Container Deployment Model
Production builds bundle the SPA into the FastAPI image, and the backend serves `index.html` for frontend routes. This simplifies deployment and ensures API and UI share a single origin. Keywords: SPA static bundle, server-side static hosting, single-origin prod.

## CLI Utilities for Auth and API Calls
The `./cli/dna` tool can create admin key pairs, impersonate users, and issue authenticated API requests with stored cookies and CSRF tokens. It is the preferred way to exercise protected endpoints during local dev. Keywords: developer tooling, auth bootstrap, authenticated curl.
