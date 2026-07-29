# Task Interaction Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let agents safely create, list, and update SQLite-backed Tasks through the existing Tool System.

**Architecture:** `AgentController` binds a request-local `ToolExecutionContext` in a `ContextVar`; `ExecutorToolProvider` injects that system context into Tool execution without changing AgentLoop or ToolExecutor. Three Task tools depend on TaskService and use only the injected context for user identity.

**Tech Stack:** Python 3.12, asyncio ContextVar, pytest/AnyIO, existing Tool System, SQLiteTaskStore

---

## File Map

- Create `app/core/tools/execution_context.py`: immutable context plus ContextVar bind/read/reset API.
- Modify `app/core/agent/controller.py`: bind context around `AgentLoop.run` with token reset in `finally`.
- Modify `app/core/tools/provider.py`: copy arguments, override system `user_id`, and inject the reserved context object.
- Create `app/plugins/tools/task.py`: Task serialization and three Task Tool implementations.
- Modify `app/core/runtime/builder.py`: construct TaskService before tool registration and register all Task tools in the single runtime registry.
- Create `tests/test_tool_execution_context.py`: lifecycle, cleanup, injection, and concurrency tests.
- Create `tests/test_task_tools.py`: schemas, behavior, serialization, forged identity, and user-isolation tests.
- Create `tests/test_agent_task_execution.py`: complete agent-to-SQLite integration path.

No other production files are in scope.

### Task 1: ToolExecutionContext lifecycle

**Files:**
- Create: `app/core/tools/execution_context.py`
- Modify: `app/core/agent/controller.py`
- Create: `tests/test_tool_execution_context.py`

- [ ] **Step 1: Write failing lifecycle tests**

Add tests that import the wished-for API:

```python
assert get_tool_execution_context() is None
first = ToolExecutionContext(user_id="user-1")
token = bind_tool_execution_context(first)
assert get_tool_execution_context() is first
reset_tool_execution_context(token)
assert get_tool_execution_context() is None
```

Add nested binding coverage proving reset restores the exact prior
context.

- [ ] **Step 2: Run RED**

```powershell
uv run pytest tests/test_tool_execution_context.py -q
```

Expected: collection error because the context module does not exist.

- [ ] **Step 3: Implement the minimal context module**

Implement:

```python
@dataclass(frozen=True, kw_only=True)
class ToolExecutionContext:
    user_id: str


_current_context: ContextVar[
    ToolExecutionContext | None
] = ContextVar("tool_execution_context", default=None)
```

Expose typed `bind_tool_execution_context`,
`get_tool_execution_context`, and `reset_tool_execution_context`.
Binding returns the ContextVar token and reset consumes it.

- [ ] **Step 4: Add controller cleanup tests**

Use a recording loop that reads the current context. Verify controller
binds the state user during `run`, then restores `None` after both
success and a raised exception.

- [ ] **Step 5: Run RED**

```powershell
uv run pytest tests/test_tool_execution_context.py -q
```

Expected: controller tests fail because AgentController does not bind
the context.

- [ ] **Step 6: Bind and reset in AgentController**

After state creation:

```python
token = bind_tool_execution_context(
    ToolExecutionContext(user_id=state.user_id)
)
try:
    await self.agent_loop.run(state)
finally:
    reset_tool_execution_context(token)
```

Keep the existing final-response validation after cleanup.

- [ ] **Step 7: Add and pass async concurrency test**

Run two controllers concurrently with `asyncio.gather`. Their loops
wait at a shared barrier/event and record context before and after the
interleaving. Assert each sees only its own user and the caller context
is restored afterward.

```powershell
uv run pytest tests/test_tool_execution_context.py -q
```

Expected: lifecycle, failure cleanup, and concurrency tests pass.

### Task 2: Provider system injection

**Files:**
- Modify: `app/core/tools/provider.py`
- Modify: `tests/test_tool_execution_context.py`

- [ ] **Step 1: Write failing provider injection tests**

Use a recording executor and a bound context. Call the provider with
`{"user_id": "forged", "value": 1}` and assert the executor receives:

```python
{
    "user_id": "system-user",
    "value": 1,
    "_tool_execution_context": context,
}
```

Assert the original input remains unchanged. Add a default-context test
showing arguments pass through unchanged when no context exists.

- [ ] **Step 2: Run RED**

```powershell
uv run pytest tests/test_tool_execution_context.py -q
```

Expected: provider forwards forged arguments unchanged.

- [ ] **Step 3: Implement provider injection**

Read the current context, shallow-copy arguments, and when a context is
present overwrite `user_id` and inject
`_tool_execution_context`. Delegate only the copied mapping to the
unchanged ToolExecutor.

- [ ] **Step 4: Run GREEN**

```powershell
uv run pytest tests/test_tool_execution_context.py tests/test_tool_provider.py -q
```

Expected: new injection tests and existing provider tests pass.

### Task 3: Task Tool behavior

**Files:**
- Create: `app/plugins/tools/task.py`
- Create: `tests/test_task_tools.py`

- [ ] **Step 1: Write failing schema and behavior tests**

Build a TaskService with `SQLiteTaskStore(tmp_path / "task.db")`.
Instantiate all three tools. Verify:

- names are `create_task`, `list_tasks`, and `update_task_status`;
- schemas contain only documented public parameters and never
  `user_id` or `_tool_execution_context`;
- create returns a JSON-serializable dict with persisted system user;
- list returns only the injected user's tasks;
- update returns the updated JSON dict;
- every return value passes `json.dumps`.

- [ ] **Step 2: Write failing security tests**

Execute through `ExecutorToolProvider` with a bound context. Verify a
forged `user_id` is overwritten for create and list. Create a task for
user A, then attempt status update as user B and expect `PermissionError`.
Call each Task tool directly without context and expect a clear
`RuntimeError`.

- [ ] **Step 3: Run RED**

```powershell
uv run pytest tests/test_task_tools.py -q
```

Expected: collection error because Task tools do not exist.

- [ ] **Step 4: Implement shared validation and serialization**

Create private helpers:

```python
def _execution_context(arguments) -> ToolExecutionContext:
    context = arguments.get("_tool_execution_context")
    if not isinstance(context, ToolExecutionContext):
        raise RuntimeError("Tool execution context is required")
    return context


def _serialize_task(task: Task) -> dict[str, str]:
    return {
        "task_id": task.task_id,
        "user_id": task.user_id,
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }
```

Do not read `arguments["user_id"]`.

- [ ] **Step 5: Implement three Tools**

Each class subclasses `Tool`, receives TaskService in `__init__`,
publishes a strict JSON schema, validates public strings, reads identity
only from `_execution_context`, and calls TaskService.

Before updating status, load the Task and compare `task.user_id` to the
context user. Raise `PermissionError` on mismatch. Convert status with
`TaskStatus(status)` and translate invalid values to a clear
`ValueError`.

- [ ] **Step 6: Run GREEN**

```powershell
uv run pytest tests/test_task_tools.py -q
```

Expected: all Task Tool behavior and security tests pass.

### Task 4: Builder and complete agent path

**Files:**
- Modify: `app/core/runtime/builder.py`
- Create: `tests/test_agent_task_execution.py`

- [ ] **Step 1: Write failing full-chain test**

Create a temporary SQLite store, TaskService, one registry containing
the Task tools, ToolExecutor, ExecutorToolProvider, AgentLoop, and
AgentController. A sequence reasoner first returns a `ToolCall` for
`create_task`, then a final answer.

Run the controller as `user-1`, then assert:

- the ToolResult is JSON-serializable and owned by `user-1`;
- TaskService lists the persisted task for `user-1`;
- a second SQLiteTaskStore instance reads the same task;
- the caller's ContextVar is restored.

- [ ] **Step 2: Run RED or validate missing production registration**

```powershell
uv run pytest tests/test_agent_task_execution.py -q
```

Expected: the direct chain may pass after Tasks 1-3; separately inspect
runtime discovery and observe Builder does not register Task tools.

- [ ] **Step 3: Reorder Builder and register tools once**

Construct SQLiteTaskStore and TaskService before the registry. Register:

```python
tool_registry.register(CalculatorTool())
tool_registry.register(CreateTaskTool(task_service))
tool_registry.register(ListTasksTool(task_service))
tool_registry.register(UpdateTaskStatusTool(task_service))
```

Keep one registry for `list_definitions`, ToolExecutor, and Provider.
Do not change Runtime.

- [ ] **Step 4: Add Builder discovery assertion**

Build Runtime with a temporary `TASK_DATABASE_PATH` and assert its
orchestrator definitions include all Task tool names. Execute a Task
tool through the runtime's existing controller path or the complete
direct chain to prove discovery and execution use the same registry.

- [ ] **Step 5: Run GREEN**

```powershell
uv run pytest tests/test_agent_task_execution.py -q
```

Expected: complete context-to-SQLite chain passes.

### Task 5: Regression and boundary verification

**Files:**
- Verify only.

- [ ] **Step 1: Run focused tests**

```powershell
uv run pytest tests/test_tool_execution_context.py tests/test_task_tools.py tests/test_agent_task_execution.py tests/test_tool_provider.py tests/test_agent_controller.py -q
```

Expected: zero failures.

- [ ] **Step 2: Run complete suite**

```powershell
uv run pytest
```

Expected: zero failures and errors.

- [ ] **Step 3: Check architecture boundaries**

Confirm no phase diff in AgentLoop, ToolExecutor, Runtime, AgentContext,
Memory, or EventBus. Confirm Task tools do not import AgentController,
Runtime, AgentState, SQLiteTaskStore, or ContextVar directly. Confirm
Tool definitions do not expose `user_id`.

- [ ] **Step 4: Check scope**

Search changed production files for planner, scheduler, reminder,
workflow, worker, queue, and task decomposition behavior. Confirm none
was introduced.

## Test Strategy

Use strict test-first cycles at each boundary: ContextVar lifecycle,
controller propagation, provider injection, Task Tool behavior, then
the complete Agent-to-SQLite path. Real SQLite databases live under
`tmp_path`; mocks are limited to observing context propagation and
provider arguments.

## Risks

- Failing to reset in `finally` could leak identity into later work in
  the same async task.
- A mutable provider field would race under concurrent requests;
  ContextVar must remain the only request-local storage.
- Mutating the LLM argument dictionary could corrupt recorded ToolCall
  history; Provider must copy before injection.
- Updating by task ID without ownership validation would enable
  cross-user mutation.
- Registering Task tools in a second registry would split discovery
  from execution.
- Injected private arguments must never appear in ToolDefinition
  schemas or JSON output.
