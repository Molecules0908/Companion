# v0.23 Task Progress & Observation Foundation Design

## Goal

Provide a derived, read-only TaskProgress snapshot computed from a
Task's Steps and each Step's latest Execution.

## Architecture

```text
TaskProgressService
        |
        +-- TaskService.get_task(task_id)
        +-- TaskService.list_steps(task_id)
        +-- TaskService.list_executions(step_id)
        |
        +-- TaskProgress
```

TaskProgressService depends only on TaskService. It does not depend on
TaskStore, SQLiteTaskStore, ExecutionEngine, TaskExecutionLoop, Runtime,
or Orchestrator.

## TaskProgress Model

TaskProgress is a frozen, keyword-only dataclass with:

- `task_id: str`
- `total_steps: int`
- `completed_steps: int`
- `failed_steps: int`
- `current_step_id: str | None`
- `status: TaskProgressStatus`
- `created_at: datetime`, defaulting to a UTC-aware current time

TaskProgressStatus is a string Enum with PENDING, RUNNING, COMPLETED,
and FAILED. Both types are exported from `app.core.task`.

TaskProgress is a derived observation snapshot, not a persisted entity.
It has no UUID, independent lifecycle, database table, or lookup ID.

## Latest Execution Rule

For each TaskStep, the Service obtains its Execution history through
`TaskService.list_executions(step_id)` and selects exactly one record:
the Execution whose `created_at` is greatest.

Historical states are not accumulated. If an older Execution is
COMPLETED and the newest Execution is FAILED, that Step is FAILED.
When equal timestamps occur, `max` retains the first matching record
from TaskService's returned order.

The latest Execution maps to observed Step state as follows:

- no Execution or PENDING -> PENDING
- RUNNING -> RUNNING
- COMPLETED -> COMPLETED
- FAILED or CANCELLED -> FAILED

## Task Progress Rules

Task-level status precedence is:

1. No Steps -> PENDING.
2. Any observed FAILED Step -> FAILED.
3. Otherwise, any observed RUNNING Step -> RUNNING.
4. Otherwise, if every Step is COMPLETED -> COMPLETED.
5. Otherwise -> PENDING.

`completed_steps` counts Steps whose latest observed state is
COMPLETED. `failed_steps` counts Steps whose latest observed state is
FAILED, including CANCELLED Executions. No historical Execution is
counted more than once.

## Current Step

Steps are stably sorted using only `step.order`.
`current_step_id` is the first Step in that order whose latest observed
state is not COMPLETED. Failed, running, and pending Steps therefore
remain current candidates.

When all Steps are completed or there are no Steps,
`current_step_id` is `None`.

## Errors and Side Effects

`get_progress(task_id)` first calls `TaskService.get_task(task_id)`.
Missing Task `KeyError` propagates unchanged. TaskService errors while
listing Steps or Executions also propagate.

The Service does not mutate Task, TaskStep, or TaskExecution snapshots,
does not update Task status, and performs no persistence.

## Orchestrator and Builder

ConversationOrchestrator accepts optional `task_progress_service` and
exposes `get_task_progress(task_id)`. It delegates directly or raises
`RuntimeError("TaskProgressService is not configured")`.

Existing handle, reason, plan, create_plan_steps, and resolve_action
methods remain unchanged.

Builder constructs TaskProgressService with the existing unique
TaskService and injects it into the Orchestrator. No second TaskService
or Store is created.

## Testing

- Model: UTC-aware default time, frozen assignment, exact fields.
- Service: empty Task, single completion, multi-Step running progress,
  FAILED-over-RUNNING precedence, CANCELLED mapping, latest Execution
  selection, stable order, current Step, and missing Task propagation.
- Orchestrator: delegation and exact missing-service error.
- Builder: service availability and TaskService identity reuse.
- Regression: ExecutionEngine, TaskExecutionLoop, Planner, and
  ActionResolver remain unchanged.

## Scope

This phase adds no Retry, Reflection, Scheduler, Worker, Queue,
automatic recovery, automatic Task status changes, persistence, or LLM
judgment. Existing uncommitted v0.20-v0.22 work remains the baseline and
is not reset, restored, cleaned, or overwritten.
