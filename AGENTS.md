# DNA Agent Map

This file is a map, not a manual. Use it to quickly find the source of truth for architecture, standards, and delivery expectations as DNA evolves into a full ERP platform.

## Product North Star
- DNA is an API-first, CLI-first, multi-tenant ERP platform for consulting companies.
- The current shipped module is timesheets, but implementation quality must match reference-grade standards for future domains.
- Every domain should be designed so humans and agents can safely extend it.

## Start Here (Architecture Index)
- System entry point: `docs/architecture/index.md`
- Authoritative constraints and ADR queue: `docs/architecture/decision-backlog.md`
- Bounded contexts and ownership: `docs/architecture/bounded-context-map.md`
- Domain implementation blueprint: `docs/architecture/domain-blueprint-template.md`

## Architecture Map by Concern
- API shape, idempotency, error contracts: `docs/architecture/api-contracts.md`
- Domain/data boundaries and `vw_*` read contracts: `docs/architecture/domain-data.md`
- Security, authn/authz, audit: `docs/architecture/security-authz-audit.md`
- Async workflows and Temporal integration: `docs/architecture/async-integrations.md`
- Shared semantics and reference language: `docs/architecture/shared-semantic-kernel.md`
- Reference data ownership strategy: `docs/architecture/reference-data-strategy-v1.md`
- Quality gates, testing, operations: `docs/architecture/quality-operations.md`
- CLI surface and operator model: `docs/architecture/cli-first.md`

## Code Map (Current)
- Backend app: `server/app`
- API layer: `server/app/api` (depends on services/auth/core only)
- Services layer: `server/app/services` (business logic + DB access)
- Core models/contracts: `server/app/core`
- DB models/migrations: `server/app/db`
- Frontend app: `client/src`
- Local developer entrypoint: `README.md` and `setup.md`

## Non-Negotiable Engineering Rules
- Use `bd` for planning and execution tracking. Do not create parallel TODO tracking.
- APIs must be typed and resource-oriented; service methods must use typed DTOs.
- All domain writes enforce tenant isolation, policy checks, auditability, and idempotency.
- Cross-domain reads must use published `vw_*` interfaces only.
- Temporal is required for async orchestration; outbox + workflow patterns are default.
- Prefer additive evolution; avoid breaking contract changes.

## Reference Domain Standard (Use for Time/Timesheets)
Use one domain as the reference implementation for all future domains.

Required breadth in the reference domain:
- Workflow/state-machine correctness
- Notifications (event to delivery integration seam)
- Temporal jobs and retries
- Multi-tenant isolation and tenant-specific policy resolution
- Authorization and policy-engine integration
- Idempotent mutations + consistent error contracts
- Audit trail and domain events/outbox integration

Required quality bar:
- TDD first (red -> green -> refactor)
- Strong naming and explicit invariants in code
- High-value tests for edge cases and failure modes
- Minimal mocking; prefer fake test doubles over mocking libraries
- Integration-heavy validation at service/API boundaries

## Testing and Delivery Flow
1. Read relevant architecture docs before coding.
2. Create/claim `bd` task and define acceptance criteria.
3. Write failing tests first.
4. Implement minimal code to pass.
5. Refactor with tests green.
6. Commit after each completed task.
7. Move to next `bd` task.

## Runtime and Local Dev Notes
- Frontend dev server: `http://localhost:5173`
- Backend API server: `http://localhost:8000`
- Vite proxies `/api` and `/auth` in local development.
- If local servers are needed and not running, ask the developer to start them.

## Task Tracking
- Check ready work: `bd ready --json`
- Create task: `bd create ... --json`
- Claim task: `bd update <id> --claim --json`
- Close task: `bd close <id> --reason "Completed" --json`

## Definition of Done (Per Task)
- Tests added/updated and passing for changed behavior.
- Architecture constraints validated for touched areas.
- `bd` status updated.
- Git commit created before starting the next task.

<!-- BEGIN BEADS INTEGRATION -->
## Issue Tracking with bd (beads)

**IMPORTANT**: This project uses **bd (beads)** for ALL issue tracking. Do NOT use markdown TODOs, task lists, or other tracking methods.

### Why bd?

- Dependency-aware: Track blockers and relationships between issues
- Git-friendly: Dolt-powered version control with native sync
- Agent-optimized: JSON output, ready work detection, discovered-from links
- Prevents duplicate tracking systems and confusion

### Quick Start

**Check for ready work:**

```bash
bd ready --json
```

**Create new issues:**

```bash
bd create "Issue title" --description="Detailed context" -t bug|feature|task -p 0-4 --json
bd create "Issue title" --description="What this issue is about" -p 1 --deps discovered-from:bd-123 --json
```

**Claim and update:**

```bash
bd update <id> --claim --json
bd update bd-42 --priority 1 --json
```

**Complete work:**

```bash
bd close bd-42 --reason "Completed" --json
```

### Issue Types

- `bug` - Something broken
- `feature` - New functionality
- `task` - Work item (tests, docs, refactoring)
- `epic` - Large feature with subtasks
- `chore` - Maintenance (dependencies, tooling)

### Priorities

- `0` - Critical (security, data loss, broken builds)
- `1` - High (major features, important bugs)
- `2` - Medium (default, nice-to-have)
- `3` - Low (polish, optimization)
- `4` - Backlog (future ideas)

### Workflow for AI Agents

1. **Check ready work**: `bd ready` shows unblocked issues
2. **Claim your task atomically**: `bd update <id> --claim`
3. **Work on it**: Implement, test, document
4. **Discover new work?** Create linked issue:
   - `bd create "Found bug" --description="Details about what was found" -p 1 --deps discovered-from:<parent-id>`
5. **Complete**: `bd close <id> --reason "Done"`

### Auto-Sync

bd automatically syncs via Dolt:

- Each write auto-commits to Dolt history
- Use `bd dolt push`/`bd dolt pull` for remote sync
- No manual export/import needed!

### Important Rules

- ✅ Use bd for ALL task tracking
- ✅ Always use `--json` flag for programmatic use
- ✅ Link discovered work with `discovered-from` dependencies
- ✅ Check `bd ready` before asking "what should I work on?"
- ❌ Do NOT create markdown TODO lists
- ❌ Do NOT use external issue trackers
- ❌ Do NOT duplicate tracking systems

For more details, see README.md and docs/QUICKSTART.md.

## Landing the Plane (Session Completion)

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   bd sync
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds

<!-- END BEADS INTEGRATION -->
