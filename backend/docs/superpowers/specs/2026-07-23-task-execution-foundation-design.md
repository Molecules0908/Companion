# v0.17 Task Execution Foundation Design

## Goal

Add immutable execution history records to TaskStep without adding
execution, orchestration, scheduling, or retry behavior.

## Scope

This phase adds TaskExecution core types, TaskStore operations, SQLite
persistence, TaskService lifecycle operations, and tests. It does not
modify AgentLoop, AgentController, Runtime, AgentContext, Memory,
EventBus, ToolExecutor, Task tools, or TaskStep status behavior.

## Core Model

`TaskExecutionStatus` is a string Enum with PENDING, RUNNING,
COMPLETED, FAILED, and CANCELLED.

`TaskExecution` is a frozen, keyword-only dataclass with:

- `step_id: str`
- `status: TaskExecutionStatus`
- `result: str | None = None`
- `error: str | None = None`
- `execution_id: str`, default UUID4 string
- `created_at: datetime`, default UTC-aware current time
- `finished_at: datetime | None = None`

The model is an immutable snapshot and has no database or execution
dependencies. Both new types are exported by `app.core.task`.

## Architecture

```text
TaskExecution
      |
      v
TaskService
      |
      v
TaskStore Protocol
      |
      v
SQLiteTaskStore -> task_executions
```

## Store Contract

Extend TaskStore with `save_execution`, `get_execution`,
`list_executions`, `update_execution`, and `delete_executions`.

Saving a duplicate ID is rejected. Missing get returns None. Missing
update raises KeyError. History is ordered by created_at ascending.

## SQLite Persistence

Create:

```sql
CREATE TABLE IF NOT EXISTS task_executions (
    execution_id TEXT PRIMARY KEY,
    step_id TEXT NOT NULL,
    status TEXT NOT NULL,
    result TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    finished_at TEXT
)
```

All SQL is parameterized. Times use UTC ISO strings. Nullable
finished_at is restored as either None or a UTC-aware datetime.
`update_execution` omits created_at. No foreign key, cascade, automatic
cleanup, or lifecycle trigger is added.

## TaskService

`create_execution(step_id)` first verifies the TaskStep exists, then
creates and saves a PENDING execution with empty result, error, and
finished time.

`get_execution(execution_id)` raises KeyError when missing.
`list_executions(step_id)` verifies the Step before delegating.

`update_execution_status` performs:

```text
get_execution -> dataclasses.replace -> update_execution
```

For PENDING and RUNNING, finished_at is None. For COMPLETED, FAILED,
and CANCELLED, it is the current UTC time. Reopening a terminal record
to a non-terminal state clears finished_at. Result and error are stored
exactly as supplied, with no inference, mutual exclusion, or cleanup.

Execution operations never update TaskStep.

The Store supports delete_executions for persistence completeness. No
Service deletion method is added because it is outside the requested
Service API.

## Testing

- Core tests cover enum values, defaults, UUID uniqueness, UTC-aware
  creation time, nullable fields, and frozen behavior.
- SQLite tests cover save/get, unknown IDs, ordering, cross-instance
  recovery, duplicate IDs, update, created-time preservation,
  finished-time restoration, missing update, and delete-by-step.
- Service tests use a recording fake to verify create/get/list, missing
  behavior, exact get/replace/update ordering, finished-time lifecycle,
  raw result/error storage, and unchanged TaskStep snapshots.
- Final gate: `uv run pytest`.

## Boundary Check

No Agent, Runtime, Context, Memory, Event, Tool, Planner, Scheduler,
Worker, Queue, Retry, Reflection, automatic execution, or Step
orchestration behavior is introduced.
