# Execution Engine Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Execute one explicit Tool request while persisting its TaskExecution lifecycle.

**Architecture:** ExecutionEngine coordinates existing TaskService and ToolProvider abstractions. Builder shares the existing production instances and exposes the Engine through Orchestrator without changing Runtime or agent behavior.

**Tech Stack:** Python 3.12 dataclasses, asyncio, json, pytest

---

## File Map

- Create `app/core/execution/models.py`: ExecutionRequest.
- Create `app/core/execution/engine.py`: lifecycle coordinator.
- Create `app/core/execution/__init__.py`: public exports.
- Modify `app/modules/task/service.py`: public get_step and reuse.
- Modify `app/core/orchestrator/orchestrator.py`: optional Engine
  attribute only.
- Modify `app/core/runtime/builder.py`: shared dependency wiring.
- Create `tests/test_execution_request.py`.
- Create `tests/test_execution_engine.py`.
- Create `tests/test_runtime_execution.py`.
- Modify Step Service tests for get_step behavior.

### Task 1: ExecutionRequest RED/GREEN

- [ ] Write tests for UUID uniqueness, UTC-aware created_at, frozen
  fields, independent dictionaries, and defensive copying.
- [ ] Run the file; expect missing module import.
- [ ] Implement the frozen keyword-only model with default factories and
  shallow copy in `__post_init__`.
- [ ] Re-run; expect GREEN.

### Task 2: TaskService.get_step RED/GREEN

- [ ] Add Service tests for existing and missing Step and retain the
  update call-order assertion.
- [ ] Run; expect missing method.
- [ ] Implement get_step and route update_step_status through it.
- [ ] Re-run existing Step tests; expect GREEN.

### Task 3: ExecutionEngine RED/GREEN

- [ ] Write recording Service and Provider tests for exact lifecycle
  order, RUNNING before Tool call, copied arguments, string result,
  JSON dict/list/scalar results, Tool exception, serialization
  exception, unchanged Step, and saved history.
- [ ] Add missing-Step, create failure, RUNNING update failure, and final
  update failure propagation tests.
- [ ] Run; expect missing Engine import.
- [ ] Implement execute and a private normalization helper. Catch only
  Tool invocation and normalization errors; persist FAILED and return
  it.
- [ ] Re-run Engine and execution Service tests; expect GREEN.

### Task 4: Builder RED/GREEN

- [ ] Write runtime test requiring
  `runtime.orchestrator.execution_engine` and identity sharing with
  Orchestrator TaskService, Task Tool, AgentLoop ToolProvider, and the
  existing Registry/Executor path.
- [ ] Run; expect Engine absent.
- [ ] Add optional Orchestrator attribute without changing existing
  methods.
- [ ] Construct Engine from current task_service and tool_provider, then
  inject it.
- [ ] Re-run Runtime tests; expect GREEN.

### Task 5: Verification

- [ ] Run focused Request, Engine, Task Service, Tool, Runtime, and
  SQLite tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm no diff in AgentLoop, AgentController, Runtime,
  AgentContext, Memory, EventBus, ToolExecutor, ToolProvider, or Tools.
- [ ] Confirm no automatic execution, scheduling, worker, queue, retry,
  reflection, Planner binding, or Multi-Agent behavior.

## Risks

- Catching persistence failures would falsely imply a saved lifecycle;
  only Tool and serialization errors are converted.
- Passing the Request dictionary directly would allow Tool mutation.
- JSON encoding must preserve non-ASCII and use stable key ordering.
- A second Provider or Service in Builder would break shared identity.
- Engine execution without ToolExecutionContext may cause contextual
  Task Tools to fail; that Tool error is correctly recorded as FAILED,
  and no identity is fabricated.
