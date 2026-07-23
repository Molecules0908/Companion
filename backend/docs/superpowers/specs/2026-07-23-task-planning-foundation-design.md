# v0.16 Task Planning Foundation Design

## Goal

Extend the Task domain with immutable, persistable, user-isolated
TaskStep snapshots without adding planning or execution behavior.

## Scope

This phase adds TaskStep core types, TaskStore operations, SQLite
persistence, TaskService operations, two Task Step tools, Builder
registration, and tests.

It does not modify AgentLoop, Runtime, AgentContext, Memory, EventBus,
or ToolExecutor. AgentController requires no change. It does not add a
Planner, automatic or LLM-generated decomposition, scheduling,
workflow, reflection, background work, DAG behavior, or execution.

## Core Model

Add `TaskStepStatus`, a string Enum with PENDING, RUNNING, COMPLETED,
FAILED, and CANCELLED.

Add `TaskStep` as a frozen, keyword-only dataclass with:

- `task_id: str`
- `title: str`
- `status: TaskStepStatus`
- `order: int`
- `step_id: str`, default UUID4 string
- `created_at: datetime`, default UTC-aware current time
- `updated_at: datetime`, default UTC-aware current time

The model remains independent of storage and infrastructure. The core
Task package exports TaskStep and TaskStepStatus alongside Task and
TaskStatus.

## Architecture

```text
TaskStep Core Model
        |
        v
TaskService
        |
        v
TaskStore Protocol
        |
        v
SQLiteTaskStore -> task_steps table
```

Tools remain adapters over TaskService:

```text
ToolExecutionContext -> Task Step Tool -> TaskService
```

## TaskStore Contract

Extend the protocol with:

- `save_step(step) -> None`
- `get_step(step_id) -> TaskStep | None`
- `get_steps(task_id) -> list[TaskStep]`
- `update_step(step) -> None`
- `delete_steps(task_id) -> None`

Duplicate `step_id` insertion is rejected. Updating a missing step
raises `KeyError`. Step reads are ordered by ascending `step_order`.

## SQLite Persistence

Create this table during existing schema initialization:

```sql
CREATE TABLE IF NOT EXISTS task_steps (
    step_id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL,
    title TEXT NOT NULL,
    status TEXT NOT NULL,
    step_order INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
```

The schema intentionally has no foreign key, cascade, or order
uniqueness constraint. All SQL is parameterized. Times are normalized
to UTC ISO strings and restored as UTC-aware datetimes. Status strings
are restored as TaskStepStatus.

`update_step` updates task ID, title, status, order, and updated time,
but omits created time so the stored creation timestamp is preserved.

## TaskService

`create_step(task_id, title, order)` first verifies the parent Task,
creates a PENDING TaskStep, saves it, and returns it.

`list_steps(task_id)` verifies the parent Task, then delegates to
`get_steps`.

`update_step_status(step_id, status)` performs the required sequence:

```text
get_step -> dataclasses.replace -> update_step
```

The replacement keeps `step_id`, `task_id`, title, order, and
created_at while setting status and a new UTC `updated_at`. A missing
step raises `KeyError`.

`delete_steps(task_id)` delegates to the Store. Existing `delete_task`
does not implicitly cascade; deletion remains explicit.

## Task Step Tools

Add `CreateTaskStepTool` named `create_task_step` with public arguments
`task_id`, `title`, and integer `order`.

Add `ListTaskStepsTool` named `list_task_steps` with public argument
`task_id`.

Neither schema exposes `user_id` or private execution context. Each
tool reads user identity only from the injected ToolExecutionContext,
loads the parent Task, and rejects access unless its `user_id` matches.

Tools return JSON-safe dictionaries with step ID, Task ID, title,
status string, integer order, and ISO timestamps.

No Step status update Tool is added in this phase.

## Builder

Register both Step tools in the runtime's existing ToolRegistry using
the existing TaskService. Discovery and execution continue to use that
single registry.

## Testing

- `test_task_steps.py`: enum, immutable model, UUID/UTC defaults,
  Service create/list/update/delete, missing behavior, and immutable
  replacement.
- `test_task_step_sqlite_store.py`: save/get, cross-instance recovery,
  order, update persistence, created-time preservation, UTC recovery,
  missing update, and deletion.
- `test_task_step_tools.py`: schemas, create/list JSON output,
  ToolExecutionContext identity, forged user rejection, and cross-user
  isolation.
- Existing Builder tests are updated to expect Step tool discovery.
- Final gate: `uv run pytest`.

## Boundary Check

Completion requires confirming no phase diff in AgentLoop,
AgentController, Runtime, AgentContext, Memory, EventBus, or
ToolExecutor. Task Step tools must not depend on AgentState, Runtime,
SQLiteTaskStore, or user-provided identity. No planning, decomposition,
scheduling, workflow, reflection, or background execution behavior is
introduced.
