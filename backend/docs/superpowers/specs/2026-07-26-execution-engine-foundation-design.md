# v0.20 Execution Engine Foundation Design

## Goal

Add an explicit execution coordinator that turns one ExecutionRequest
into a persisted TaskExecution by invoking ToolProvider.

## Architecture

```text
ExecutionRequest
       |
       v
ExecutionEngine
   |         |
   v         v
TaskService  ToolProvider
   |
   v
TaskStore -> SQLiteTaskStore
```

ExecutionEngine depends only on TaskService and ToolProvider. It does
not depend on Store, SQLite, Runtime, Orchestrator, AgentLoop, or
AgentController.

## ExecutionRequest

ExecutionRequest is a frozen, keyword-only dataclass with `step_id`,
`tool_name`, and `arguments`, plus default UUID4 request ID and
UTC-aware creation time.

`arguments` remains a dict API. `__post_init__` installs a defensive
shallow copy so caller mutation does not alter the request. Frozen
semantics protect the field reference, not nested mutable content.

## Execution Lifecycle

`ExecutionEngine.execute` is asynchronous and performs:

```text
TaskService.get_step
TaskService.create_execution                  # PENDING
TaskService.update_execution_status(RUNNING)
ToolProvider.execute(tool_name, arguments copy)
normalize result
TaskService.update_execution_status(COMPLETED or FAILED)
```

The Step is read only. Its status and timestamps are never changed.

Strings are stored unchanged. Other successful results are serialized
with `json.dumps(value, ensure_ascii=False, sort_keys=True)`. The
Engine never uses `str(dict)`.

ToolProvider and JSON serialization exceptions become a persisted
FAILED execution with `result=None` and `error=str(exception)`. No
traceback or exception object is stored, and the handled exception does
not propagate.

Missing Steps, execution creation failures, and any execution status
persistence failure propagate. These failures mean the lifecycle
cannot be reliably established or saved.

## TaskService

Add `get_step(step_id)` with uniform KeyError behavior. Existing
`update_step_status` reuses it while retaining the required
get/replace/update flow.

## Orchestrator and Builder

ConversationOrchestrator accepts optional `execution_engine` and only
exposes it. Existing handle, reason, plan, and create_plan_steps methods
do not call it.

Builder creates one Engine with the existing TaskService and
ExecutorToolProvider. Task tools, PlanTaskBridge, Orchestrator, and
Engine share TaskService. AgentLoop and Engine share ToolProvider. No
duplicate Store, Service, Registry, Executor, or Provider is created.

## Testing

- Request tests cover UUID, UTC, frozen assignment, independent
  defaults, and caller-dict defensive copying.
- Service tests cover get_step and unchanged update semantics.
- Engine tests use recording dependencies to verify exact lifecycle
  order, RUNNING before Tool invocation, argument copying, string and
  JSON results, Tool and serialization failure, unchanged Step,
  execution history, and propagation boundaries.
- SQLite integration verifies a completed execution persists through
  the real TaskService.
- Builder tests verify Engine exposure and dependency object identity.
- Final gate: `uv run pytest`.

## Boundaries

No automatic scan or loop, Scheduler, Worker, Queue, Retry, Planner
Tool binding, Reflection, Multi-Agent behavior, Step status update, or
automatic invocation is introduced.
