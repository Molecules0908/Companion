# v0.15 Task Interaction Layer Design

## Goal

Allow the agent to create, list, and update Tasks through the Tool
System without exposing `user_id` to the LLM or coupling tools to
Runtime and agent state.

## Scope

This phase adds three Task tools, a system-owned tool execution context,
context propagation at the controller/provider boundary, production
registration, and tests.

It does not modify AgentLoop, ToolExecutor, Runtime, AgentContext,
Memory, or EventBus. It does not add planners, automatic task creation,
task decomposition, schedulers, reminders, workflows, workers, or
queues.

## Considered Approaches

### Selected: ContextVar at Controller and Provider Boundaries

`AgentController` binds a `ToolExecutionContext` before entering
`AgentLoop.run`. `ExecutorToolProvider` reads it and injects the
system-owned `user_id` into tool execution arguments. A ContextVar
token is reset in `finally`.

This keeps AgentLoop and ToolExecutor unchanged, supports asynchronous
request isolation, and makes the system value override any forged LLM
value.

### Rejected: Pass User Context Through AgentLoop

Adding context parameters to `AgentLoop` and `ToolProvider.execute`
would make the loop aware of tool-specific execution context and
violate the explicit boundary.

### Rejected: Mutable User State on the Provider

Setting a current user property on a shared provider would permit
concurrent requests to overwrite each other. It also has unreliable
cleanup behavior on exceptions.

## Architecture

```text
AgentController
    |
    | bind ToolExecutionContext(user_id)
    v
ContextVar
    |
    | read and inject protected arguments
    v
ExecutorToolProvider
    |
    v
ToolExecutor (unchanged)
    |
    v
Task Tool
    |
    v
TaskService
    |
    v
TaskStore Protocol -> SQLiteTaskStore
```

The same `ToolRegistry` supplies both discovery definitions to the
orchestrator and executable tools to `ToolExecutor`.

## ToolExecutionContext

Add a focused frozen dataclass:

```python
@dataclass(frozen=True, kw_only=True)
class ToolExecutionContext:
    user_id: str
```

The context contains no Runtime, AgentState, TaskService, registry, or
event objects.

The context module owns a private `ContextVar[ToolExecutionContext |
None]` with a default of `None` and exposes focused bind, read, and
reset functions. Binding returns the ContextVar token. Reset uses that
token so nested invocations restore the previous value exactly.

When no context is bound, `ExecutorToolProvider` does not inject
`user_id`; ordinary context-free tools continue to work unchanged.
Task tools detect the absent system value and raise a clear runtime
error.

## AgentController

After creating `AgentState`, the controller binds:

```text
ToolExecutionContext(user_id=state.user_id)
```

It calls `AgentLoop.run` inside `try` and resets the token in `finally`.
Cleanup therefore occurs after success, ordinary exceptions, and
cancellation.

AgentLoop receives the same state and uses the same provider API as
before. It does not import or reference the execution context.

## ExecutorToolProvider

Before delegating to `ToolExecutor`, the provider copies the LLM
arguments. If a system context exists, it sets the `user_id` key from
the context after the copy and injects the complete context under a
private reserved argument:

```python
injected_arguments = dict(arguments)
injected_arguments["user_id"] = context.user_id
injected_arguments["_tool_execution_context"] = context
```

This ordering gives the system value highest priority. The caller's
argument dictionary is not mutated. The private context argument is
never included in ToolDefinition schemas. The provider continues to
use the same executor and registry.

## Task Tools

Add `app/plugins/tools/task.py` with:

- `CreateTaskTool(TaskService)`
- `ListTasksTool(TaskService)`
- `UpdateTaskStatusTool(TaskService)`

Their public JSON schemas never contain `user_id`.

`CreateTaskTool` accepts `title` and `description`, validates both as
strings, reads `user_id` only from the injected context object, and calls
`TaskService.create_task`.

`ListTasksTool` declares an empty object schema, uses the injected
context object, and calls `TaskService.list_tasks`.

`UpdateTaskStatusTool` accepts `task_id` and `status`, validates the
identifier, converts the status string to `TaskStatus`, reads user
identity only from the injected context object, and first loads the
task. It rejects a task owned by another user before calling
`TaskService.update_status`.

This ownership check is required because `update_status(task_id, status)`
does not accept a user identifier. A guessed task ID must not permit
cross-user mutation.

All tools return JSON-serializable dictionaries or lists. A Task is
serialized with:

- `task_id`
- `user_id`
- `title`
- `description`
- `status`
- UTC ISO `created_at`
- UTC ISO `updated_at`

Including `user_id` in the result is safe system output; it is not an
LLM-controlled input.

## Builder Wiring

Builder creates the SQLite store and TaskService before registering
tools. It registers Calculator and all three Task tools in one
`ToolRegistry`. The registry's `list_definitions` supplies discovery
and its `ToolExecutor` supplies execution.

No second registry is introduced.

## Testing

`tests/test_tool_execution_context.py` verifies:

- default context is absent;
- binding and token reset restore the previous context;
- controller resets context after success and failure;
- concurrent asynchronous controller runs observe only their own
  `user_id`;
- provider overwrites a forged LLM `user_id` and leaves the caller's
  dictionary unchanged.

`tests/test_task_tools.py` uses SQLite under `tmp_path` and verifies:

- definitions do not expose `user_id`;
- Task tools ignore any direct `user_id` argument and use only the
  injected context object;
- create, list, and update behavior;
- JSON serialization;
- injected user ownership;
- forged `user_id` is overwritten;
- cross-user listing and status update isolation;
- missing execution context fails clearly.

`tests/test_agent_task_execution.py` exercises:

```text
AgentController -> ContextVar -> AgentLoop -> ExecutorToolProvider
-> Task Tool -> TaskService -> SQLiteTaskStore
```

It verifies the agent-created Task is stored for the controller's user
and survives lookup through the SQLite-backed service.

The final gate is `uv run pytest`.

## Boundary Check

Completion requires confirming:

- AgentLoop, ToolExecutor, Runtime, AgentContext, Memory, and EventBus
  have no phase-specific changes;
- Task tools do not import AgentController, Runtime, AgentState, or
  SQLite;
- no Task tool accepts public `user_id` in its definition;
- TaskService remains the business boundary for Task operations;
- no planning, scheduling, workflow, reminder, worker, queue, or
  automatic task behavior was introduced.
