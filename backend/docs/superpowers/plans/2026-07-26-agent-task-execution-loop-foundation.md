# Agent Task Execution Loop Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Coordinate all existing TaskSteps through ActionResolver and ExecutionEngine in stable Step order.

**Architecture:** A focused TaskExecutionLoop validates a Task through TaskService, stably sorts its Steps, converts each ActionDecision into a defensive ExecutionRequest, and awaits the existing ExecutionEngine. Builder reuses the existing TaskService, ActionResolver, and ExecutionEngine and exposes the Loop only as an Orchestrator-held dependency.

**Tech Stack:** Python 3.12 async code and stable sorting, frozen dataclasses, pytest/AnyIO

---

## File Map

- Create `app/core/execution/task_loop.py` for task-level execution
  coordination.
- Modify `app/core/execution/__init__.py` to export TaskExecutionLoop.
- Modify `app/core/orchestrator/orchestrator.py` only to accept and retain
  an optional TaskExecutionLoop.
- Modify `app/core/runtime/builder.py` only to construct and inject the
  Loop from existing instances.
- Create `tests/test_task_execution_loop.py` for Loop behavior.
- Create `tests/test_runtime_task_execution_loop.py` for Builder identity
  wiring.

### Task 1: TaskExecutionLoop RED

- [ ] Add recording TaskService, ActionResolver, and ExecutionEngine
  test doubles that expose call order and exact arguments.
- [ ] Add an async test requiring Task validation before Step listing,
  stable `step.order` execution, correct ExecutionRequest fields, copied
  arguments, multiple COMPLETED results, and unchanged TaskSteps.
- [ ] Add tests for a fresh empty result, repeated execution despite
  existing history, FAILED stop behavior, resolver exception identity,
  engine exception identity, and missing Task propagation.
- [ ] Run `uv run pytest tests/test_task_execution_loop.py -q`.
- [ ] Expect collection failure because
  `app.core.execution.task_loop.TaskExecutionLoop` does not exist.

### Task 2: TaskExecutionLoop GREEN

- [ ] Create `app/core/execution/task_loop.py` with the exact constructor:

```python
def __init__(
    self,
    task_service: TaskService,
    action_resolver: ActionResolver,
    execution_engine: ExecutionEngine,
) -> None:
```

- [ ] Implement `run` by calling `get_task`, calling `list_steps`,
  applying `sorted(steps, key=lambda step: step.order)`, resolving each
  Step, constructing ExecutionRequest from the decision, awaiting the
  Engine, appending the result, and breaking only on
  `TaskExecutionStatus.FAILED`.
- [ ] Export TaskExecutionLoop from `app/core/execution/__init__.py`.
- [ ] Run `uv run pytest tests/test_task_execution_loop.py -q`.
- [ ] Expect all Loop tests to pass.

### Task 3: Builder and Orchestrator RED/GREEN

- [ ] Add a Runtime test requiring
  `runtime.orchestrator.task_execution_loop` to be TaskExecutionLoop.
- [ ] Assert identity reuse with
  `orchestrator.task_service`, `orchestrator.action_resolver`, and
  `orchestrator.execution_engine`.
- [ ] Run
  `uv run pytest tests/test_runtime_task_execution_loop.py -q`.
- [ ] Expect failure because Orchestrator does not expose the Loop.
- [ ] Add optional `task_execution_loop` constructor injection and
  assignment to ConversationOrchestrator without changing existing
  method bodies.
- [ ] Construct TaskExecutionLoop after the existing ActionResolver and
  ExecutionEngine in Builder, then inject the same object.
- [ ] Re-run the Runtime test and existing runtime execution/action
  tests; expect all to pass.

### Task 4: Regression and Boundary Verification

- [ ] Run focused execution, action, orchestrator, runtime, task, and
  planning tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Inspect imports in `task_loop.py` and confirm they are limited to
  TaskService, ActionResolver, ExecutionEngine, ExecutionRequest,
  TaskExecution, and TaskExecutionStatus.
- [ ] Compare the final diff with the recorded v0.20/v0.21 dirty baseline
  and confirm no reset, restore, cleanup, or prohibited subsystem edit.

## Risks

- Sorting the Store result in place would mutate caller-owned data;
  `sorted` must allocate a separate list.
- Adding a secondary key would violate equal-order stability; sort only
  by `step.order`.
- Querying existing execution history would incorrectly suppress repeat
  runs; the Loop must not call `list_executions`.
- Catching resolver or engine exceptions would change the approved error
  contract; only a returned FAILED status is handled locally.
- Calling ToolProvider directly would bypass ExecutionEngine lifecycle
  ownership.
- Builder edits overlap dirty v0.20/v0.21 work and must be additive.
