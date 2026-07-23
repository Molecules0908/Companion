# Plan Execution Bridge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist PlanningDecision steps as TaskSteps through the existing TaskService.

**Architecture:** PlanTaskBridge is an application adapter over TaskService. Orchestrator explicitly composes Planner and Bridge, while Builder shares one TaskService across all consumers.

**Tech Stack:** Python 3.12, existing Planning and Task modules, sqlite3, pytest

---

## File Map

- Create `app/modules/planning/__init__.py`.
- Create `app/modules/planning/bridge.py`.
- Modify `app/core/orchestrator/orchestrator.py` only for optional Bridge injection and `create_plan_steps`.
- Modify `app/core/runtime/builder.py` to build and inject the Bridge.
- Create `tests/test_plan_bridge.py`.
- Create `tests/test_plan_task_integration.py`.
- Create `tests/test_orchestrator_plan_steps.py`.
- Extend `tests/test_runtime_planning.py` for Builder identity.

### Task 1: Bridge RED/GREEN

- [ ] Write a recording Service test for exact calls, one-based order,
  returned values, duplicate/empty titles, unchanged decision, and
  independent Step IDs supplied by Service.
- [ ] Write an empty-plan test requiring no Service call.
- [ ] Write a failure test where the second call raises and the first
  persisted value remains.
- [ ] Run the file; expect missing module import.
- [ ] Implement PlanTaskBridge with only TaskService and a sequential
  enumerate loop.
- [ ] Re-run; expect GREEN.

### Task 2: Orchestrator RED/GREEN

- [ ] Write recording Planner and Bridge tests proving plan happens
  before Bridge and exact task ID/decision forwarding.
- [ ] Write exact missing-Planner and missing-Bridge tests.
- [ ] Run; expect constructor/method failures.
- [ ] Add optional Bridge and synchronous create_plan_steps without
  editing handle, reason, or plan.
- [ ] Run planning and existing Orchestrator tests; expect GREEN.

### Task 3: SQLite integration

- [ ] Write a deterministic Planner returning three steps, create a
  parent Task in tmp_path SQLite, invoke Orchestrator create_plan_steps,
  and verify persisted PENDING Steps with orders 1..3 through a second
  Store instance.
- [ ] Run and verify RED until composition is wired in the test.
- [ ] Use real PlanTaskBridge, TaskService, and SQLiteTaskStore; no mocks
  in the persistence path.
- [ ] Re-run; expect GREEN.

### Task 4: Builder RED/GREEN

- [ ] Extend runtime planning tests first to require a configured Bridge
  and object identity with Orchestrator TaskService and the create_task
  Tool's TaskService.
- [ ] Run; expect Bridge absent.
- [ ] Construct PlanTaskBridge with the existing task_service and inject
  it. Do not construct any extra Store or Service.
- [ ] Re-run Builder tests; expect GREEN.

### Task 5: Verification

- [ ] Run focused Bridge, Planning, Orchestrator, Runtime, Task, and
  SQLite tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm no diff in prohibited files and no automatic execution,
  scheduling, queueing, retry, reflection, LLM planning, rollback, or
  transaction behavior.

## Risks

- Checking Bridge before calling plan would produce the wrong missing
  dependency error when both are absent.
- Reusing titles incorrectly could mutate or normalize the decision.
- A second TaskService in Builder would split persistence and identity.
- Adding rollback would exceed the approved partial-persistence rule.
