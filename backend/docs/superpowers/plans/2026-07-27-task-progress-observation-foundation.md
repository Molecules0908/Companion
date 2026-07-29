# Task Progress & Observation Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compute an immutable TaskProgress view from Steps and each Step's latest Execution.

**Architecture:** Task Core owns the derived snapshot and status enum. A read-only TaskProgressService uses only TaskService APIs, while Orchestrator exposes explicit delegation and Builder reuses the existing TaskService instance.

**Tech Stack:** Python 3.12 dataclasses and Enum, pytest, SQLite-backed integration fixtures

---

## File Map

- Create `app/core/task/progress.py` for TaskProgress.
- Create `app/core/task/progress_state.py` for TaskProgressStatus.
- Modify `app/core/task/__init__.py` to export both types.
- Create `app/modules/task/progress.py` for TaskProgressService.
- Modify `app/core/orchestrator/orchestrator.py` only for optional service
  injection and explicit delegation.
- Modify `app/core/runtime/builder.py` only for shared-instance wiring.
- Create `tests/test_task_progress.py`.
- Create `tests/test_task_progress_service.py`.
- Create `tests/test_orchestrator_task_progress.py`.
- Create `tests/test_runtime_task_progress.py`.

### Task 1: Model RED/GREEN

- [ ] Write tests constructing TaskProgress with all required fields and
  asserting UTC-aware `created_at`, frozen reassignment failure, and
  exact TaskProgressStatus string values.
- [ ] Run `uv run pytest tests/test_task_progress.py -q`; expect import
  failure because progress types do not exist.
- [ ] Implement the string Enum, frozen keyword-only dataclass, UTC
  default factory, and package exports.
- [ ] Re-run the model tests; expect GREEN.

### Task 2: Progress Service RED/GREEN

- [ ] Write SQLite-backed service tests for missing Task and the
  zero-Step PENDING snapshot.
- [ ] Add tests whose histories prove selection by greatest
  `created_at`, COMPLETED/FAILED counts, CANCELLED-to-FAILED mapping,
  FAILED-over-RUNNING precedence, stable `step.order`, and
  `current_step_id`.
- [ ] Run `uv run pytest tests/test_task_progress_service.py -q`;
  expect import failure because TaskProgressService does not exist.
- [ ] Implement TaskProgressService using only `get_task`,
  `list_steps`, and `list_executions`, selecting latest records with
  `max(..., key=lambda execution: execution.created_at)`.
- [ ] Re-run service tests; expect GREEN.

### Task 3: Orchestrator RED/GREEN

- [ ] Write a recording-service test asserting exact task ID forwarding,
  return identity, and exact missing-service RuntimeError.
- [ ] Run `uv run pytest tests/test_orchestrator_task_progress.py -q`;
  expect constructor or method failure.
- [ ] Add optional `task_progress_service`, retain it, and add
  `get_task_progress(task_id)` without changing existing method bodies.
- [ ] Re-run Orchestrator tests; expect GREEN.

### Task 4: Builder RED/GREEN

- [ ] Write a Runtime test requiring TaskProgressService at
  `runtime.orchestrator.task_progress_service`.
- [ ] Assert its `task_service` is the same object as
  `runtime.orchestrator.task_service`.
- [ ] Run `uv run pytest tests/test_runtime_task_progress.py -q`;
  expect missing service.
- [ ] Construct TaskProgressService from the existing TaskService and
  inject it into ConversationOrchestrator.
- [ ] Re-run Runtime progress, execution, loop, action, and planning
  tests; expect GREEN.

### Task 5: Verification

- [ ] Run all focused v0.23 tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm TaskProgressService imports no Store, SQLite, Engine,
  Loop, Runtime, or Orchestrator.
- [ ] Confirm no dirty changes in AgentLoop, AgentController, Runtime,
  AgentContext, Memory, EventBus, ToolExecutor, Store, or SQLite schema.

## Risks

- Reading the last list element would rely on Store ordering rather than
  the approved `created_at` maximum rule.
- Aggregating all historical failures would misreport retried Steps.
- Checking RUNNING before FAILED would violate Task status precedence.
- Using TaskStep.status would mix execution observation with Step state.
- In-place sorting could mutate a Service-owned list; use `sorted`.
- Builder changes overlap existing dirty work and must remain additive.
