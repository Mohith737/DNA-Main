# CLI-First Architecture

## Positioning
The CLI is a machine-first client for APIs and is optimized for agent execution, not interactive terminal UX.

## Generation Model
- CLI commands are generated from OpenAPI.
- Use OpenAPI extensions (for example `x-cli-command`, `x-cli-group`, `x-cli-hidden`) to stabilize command naming and grouping.
- Pydantic request/response schemas are the source of truth for flags and JSON payload structure.

## Command Model
- Separate generated command families for queries and mutations.
- Mutation commands map to explicit API mutation endpoints and always send `Idempotency-Key`.
- Query commands map to read endpoints and support pagination flags.
- Query pagination is cursor-only and exposes cursor/limit flags (no page/offset flags).

## Behavior Rules
- Non-interactive only. No prompts.
- Deterministic exit codes.
- `stdout` contains only machine-readable result payloads.
- `stderr` contains diagnostics.
- Retries use bounded exponential backoff for network and retryable server failures.

## Output Contract
- Success output is raw JSON response payload.
- Error output is parsed problem details including:
  - `code`
  - `detail`
  - `correlation_id`
  - `remediation_hint`

## Versioning
- CLI behavior evolves from OpenAPI and extension metadata.
- Breaking command/interface changes require coordinated API+CLI version change notes.

## Inspiration
- Follow Google Cloud CLI principles: stable command hierarchy, explicit flags, script-friendly behavior, and clear machine-actionable errors.
