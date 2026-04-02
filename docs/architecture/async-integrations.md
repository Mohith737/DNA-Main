# Async Processing and Temporal

## Mandatory Runtime
Temporal is a required part of DNA architecture for asynchronous workflows and orchestration.

## Integration Pattern
- Domain write, audit record, and outbox event are written in the same DB transaction.
- Relay process reads outbox rows and starts Temporal workflows/activities.
- Outbox row status is updated based on Temporal submission/result handling.

## Non-HTTP Entrypoints and Runtime Context
- Non-HTTP entrypoints (for example: outbox relay, Temporal worker activities, scheduled jobs, CLI-invoked workers) must construct `RequestContext` explicitly at entrypoint start.
- The same dependency model applies outside FastAPI:
  - startup-built object graph provides long-lived dependencies
  - each unit of work creates its own `RequestContext` and `AsyncSession`
- A constructed `RequestContext` must carry tenant/subject context (or explicit system actor), correlation id lineage, and session handle.
- Service-to-service calls within the same unit of work must reuse the same `RequestContext`.

## Queue Topology
- Start with a single Temporal task queue.
- Scale to multi-queue only when throughput or domain ownership requires it.

## Integration Test Topology (Default)
- For high-confidence integration tests, run:
  - PostgreSQL container
  - Temporal container
  - API/relay/worker as local processes sharing the same environment profile
- This topology validates process boundaries, real network calls, and Temporal workflow execution while avoiding full multi-container app duplication.
- Temporal UI is optional for tests and should not be required by CI.

## Event Lifecycle
- `pending`
- `processing`
- `completed`
- `failed_retryable`
- `dead_letter`

## Retry and Recovery
- Use bounded exponential backoff with jitter.
- Retries and max attempts are configurable by event type.
- Dead-letter events are inspectable and replayable via controlled tooling.
- Replays preserve original correlation lineage.

## Idempotency and Safety
- Relay must be idempotent when starting workflows/activities.
- External integrations invoked by activities should include idempotency keys when supported.

## Workflow Verification Guidance
- API-triggered async workflows must be verified via blackbox outcomes:
  - call API command/query under test
  - assert resulting state via read APIs/contracts
  - assert side effects via persisted delivery records and/or stateful fake-service events
- Avoid asserting implementation internals when a contract-level assertion is available.

## Observability
- Correlation id propagates from API request to outbox and Temporal inputs.
- Track queue lag, retry counts, dead-letter counts, and workflow failure rates.
