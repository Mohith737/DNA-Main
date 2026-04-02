# DNA Setup (Junior Dev Quickstart)

This guide gets you running the DNA employee portal locally with a working backend, frontend, and test data.

## Prerequisites
- Python 3.12+ and `uv`
- Node.js + npm
- (Optional) Docker if you want Postgres instead of SQLite

## 1) Backend setup (FastAPI)
```bash
cd server
uv sync --extra dev
uv run alembic upgrade head
uv run python -m app.db.seed.seed_db
ENV=development uv run uvicorn app.main:app --reload
```
Notes:
- Default DB is SQLite at `server/local.db` unless `DATABASE_URL` is set.
- The API runs on `http://localhost:8000`.
- API JWT verification uses JWKS in production (`API_JWT_JWKS_URL`); `API_JWT_PUBLIC_KEYS` fallback is intended for local/test only.

## 2) Frontend setup (React + Vite)
```bash
cd client
npm install
npm run dev
```
Notes:
- Vite runs on `http://localhost:5173` and proxies `/api`, `/auth`, and `/health` to the backend.

## 3) Auth options
### Google OAuth (optional for local)
If you want to use the real Google login, set these in `server/.env`:
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `GOOGLE_REDIRECT_URL`
- (Optional) `POST_LOGIN_REDIRECT`, `POST_LOGOUT_REDIRECT`

### Admin impersonation (recommended for local dev + API testing)
Admin endpoints require an RS256 JWT and only allow emails in `TEST_USER_DOMAIN` (default `dna.example.com`).

1. Create an admin key pair (also updates `server/.env` with `ADMIN_JWT_PUBLIC_KEYS`):
```bash
./cli/dna auth create-key-pair
```

2. Enable impersonation in `server/.env`:
```
ALLOW_IMPERSONATE=true
```

3. Activate the local CLI environment:
```bash
./cli/dna env activate local
```

4. Create a test user (must use the test domain):
```bash
./cli/dna auth create-user intern@dna.example.com "Intern User"
```

5. Impersonate that user (stores bearer token credentials for CLI calls):
```bash
./cli/dna auth impersonate intern@dna.example.com "Intern User"
```

6. Call APIs with the authenticated CLI:
```bash
./cli/dna curl /api/v1/clients
```

Alternative: if you already have a bearer token, store it directly:
```bash
./cli/dna auth login --access-token <token> --tenant-id tenant-test
```

## 4) Playwright E2E tests
The Playwright tests live in `client/e2e/` and require both servers running.

From `client/`:
```bash
npm run test:e2e
npm run test:e2e:headed
```

Prerequisites per the tests:
- Backend running on `:8000` with `ALLOW_IMPERSONATE=true` and seed data
- Frontend running on `:5173`
- Admin JWT keys configured (see `docs/impersonation.md`)

If Playwright browsers are missing:
```bash
npx playwright install
```

## 5) Optional: Use Postgres (instead of SQLite)
```bash
docker-compose up -d db
export DATABASE_URL=postgresql+asyncpg://dna:dna@localhost:5432/dna
```
Then re-run migrations and seed:
```bash
cd server
uv run alembic upgrade head
uv run python -m app.db.seed.seed_db
```

## 6) Temporal workers + outbox relays (required for async workflows)
For local timesheet workflow execution (submission follow-up reminders, transition processing), run:

```bash
docker-compose up -d db temporal temporal-ui api temporal-worker relay
```

Checks:
- Temporal UI: `http://localhost:8088`
- API health: `http://localhost:8000/health`
- Compose logs:
  - `docker-compose logs -f relay`
  - `docker-compose logs -f temporal-worker`

## 7) Lightweight integration runtime (recommended)
For high-confidence async tests with fewer long-lived services:
- use pytest blackbox suite with automated lifecycle
- no manual runtime scripts needed

```bash
cd server
uv run pytest tests/blackbox -q
```

The blackbox fixture automatically:
- starts Postgres + Temporal with Docker Compose from pytest setup
- injects DB/Temporal/JWT/notification env config
- applies migrations and scaffolds required seed data
- starts API/relay/worker + fake email service locally
- tears everything down after the test session

## Common checks
- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/health`
- Admin impersonation requires `ALLOW_IMPERSONATE=true` and `ADMIN_JWT_PUBLIC_KEYS` set in `server/.env`.
- Production API auth should set `API_JWT_JWKS_URL` (plus optional JWKS timeout/retry/cache envs).
