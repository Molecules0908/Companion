# v0.14 Task Persistence Design

## Goal

Persist immutable Task snapshots in a dedicated SQLite database so tasks
survive store and runtime reconstruction.

## Scope

This phase changes only the Task persistence path, Task database
configuration, production wiring, and related tests.

It does not modify Memory, AgentLoop, AgentController, Runtime,
AgentContext, the Tool System, or EventBus. It does not add planning,
scheduling, task execution, queues, retries, workers, dependencies, or
task steps.

## Architecture

The dependency direction is:

```text
TaskService
    |
    v
TaskStore Protocol
    |
    v
SQLiteTaskStore
    |
    v
Dedicated SQLite task database
```

`TaskService` depends only on the `TaskStore` protocol. The production
runtime builder injects `SQLiteTaskStore`. Service unit tests use an
in-memory fake that implements the same protocol.

The existing frozen `Task` dataclass and `TaskStatus` enum remain
unchanged. Neither core Task type depends on SQLite or infrastructure.

## TaskStore Contract

`TaskStore` is a runtime-checkable structural interface with these
operations:

- `save(task) -> None`
- `get(task_id) -> Task | None`
- `list_by_user(user_id) -> list[Task]`
- `update(task) -> None`
- `delete(task_id) -> None`

`save` rejects an existing `task_id` rather than replacing it.
`update` raises `KeyError` when the task does not exist. Service methods
translate a missing result from `get` into `KeyError`, preserving clear
business-layer behavior for missing task identifiers.

## SQLite Storage

`SQLiteTaskStore` accepts a filesystem path. During initialization it
creates the parent directory when needed and creates this table:

```sql
CREATE TABLE IF NOT EXISTS tasks (
    task_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
```

All values are passed through parameterized SQL. Each operation uses a
short-lived connection so multiple store instances can share the same
database without owning a long-lived connection lifecycle.

Timestamps are normalized to UTC and stored with `datetime.isoformat()`.
Rows are reconstructed as UTC-aware datetimes and `TaskStatus` values.

`list_by_user` filters in SQL by the exact user identifier and orders by
`created_at DESC`. `update` changes user, title, description, status, and
`updated_at`, but never changes the stored `created_at`.

## Configuration and Runtime Wiring

`Settings.task_database_path` reads `TASK_DATABASE_PATH` and defaults to
`data/task.db`.

`build_runtime()` constructs:

```text
SQLiteTaskStore(settings.task_database_path) -> TaskService
```

The Task database is dedicated to Task storage. This phase neither
shares it with Memory nor changes the current Memory implementation.

## Testing

Store tests use a path under pytest's `tmp_path` and cover:

- saving and loading a complete Task snapshot;
- persistence across two store instances;
- exact user isolation and descending creation order;
- persisted status updates;
- deletion;
- restoration of UTC-aware timestamps;
- duplicate-save rejection;
- preservation of the original `created_at` during update.

The integration test sets `TASK_DATABASE_PATH` to a `tmp_path` database,
builds a runtime, creates a Task through its Task service, discards the
runtime, builds another runtime, and reads the same Task.

The full test suite is run with `uv run pytest`.

## Boundary Check

Completion requires confirming:

- `TaskService` does not import or call `sqlite3`;
- core Task model files are unchanged;
- prohibited runtime, agent, tool, event, context, and Memory files are
  unchanged by this phase;
- no planner, scheduler, worker, queue, retry, dependency, step, or task
  execution behavior was introduced.

The final report must state: current workspace Memory remains in its
existing state, Task Persistence does not involve Memory changes.
