# Task Execution Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist immutable TaskExecution history and manage its lifecycle through TaskService.

**Architecture:** TaskService creates and replaces TaskExecution snapshots through an extended TaskStore Protocol. SQLiteTaskStore persists records in task_executions while TaskStep remains unchanged.

**Tech Stack:** Python 3.12 dataclasses and Enum, sqlite3, pytest

---

## File Map

- Create `app/core/task/execution_state.py`: string status Enum.
- Create `app/core/task/execution.py`: immutable execution snapshot.
- Modify `app/core/task/__init__.py`: export both types.
- Modify `app/modules/task/store.py`: add five execution operations.
- Modify `app/modules/task/service.py`: add create/get/list/update lifecycle.
- Modify `app/modules/task/sqlite_store.py`: schema, CRUD, conversion.
- Create `tests/test_task_execution.py`: core model tests.
- Create `tests/test_task_execution_service.py`: Service behavior tests.
- Create `tests/test_task_execution_sqlite_store.py`: persistence tests.

### Task 1: Core and Service RED/GREEN

- [ ] Write core tests for status values, defaults, unique IDs,
  UTC-aware created_at, nullable fields, and frozen behavior.
- [ ] Write Service tests with a fake Store covering Step existence,
  create/get/list, missing errors, get-before-update call order,
  immutable replacement, terminal finished_at, reopening cleanup,
  result/error preservation, and unchanged Step status.
- [ ] Run both test files; expect import failures.
- [ ] Implement TaskExecutionStatus and TaskExecution and export them.
- [ ] Extend TaskStore Protocol with the five requested methods.
- [ ] Implement Service methods. Derive finished_at from the target
  status and call replace before update_execution.
- [ ] Re-run both test files; expect GREEN.

### Task 2: SQLite RED/GREEN

- [ ] Write tmp_path tests for save/get, unknown ID, ascending history,
  cross-instance recovery, duplicate ID, update, missing update,
  created_at preservation, nullable and populated finished_at recovery,
  UTC awareness, and delete-by-step isolation.
- [ ] Run the SQLite execution tests; expect missing method failures.
- [ ] Add the exact task_executions schema without foreign keys or
  cascades.
- [ ] Implement parameterized CRUD and nullable datetime conversion.
- [ ] Run new execution SQLite tests plus existing Task/Step SQLite
  tests; expect GREEN.

### Task 3: Verification

- [ ] Run focused execution tests.
- [ ] Run `uv run pytest` and require zero failures/errors.
- [ ] Run `git diff --check`.
- [ ] Confirm no diff in AgentLoop, AgentController, Runtime,
  AgentContext, Memory, EventBus, ToolExecutor, Task Tool, or TaskStep
  status logic.
- [ ] Confirm no Planner, Scheduler, Worker, Queue, Retry, Reflection,
  automatic execution, or Step orchestration behavior.

## Test Strategy

Use strict test-first cycles for domain/Service and SQLite. Service
tests record Store calls and retain the original Step reference to
prove no Step mutation. SQLite tests use only tmp_path databases.

## Risks

- finished_at can become stale when reopening unless non-terminal
  updates explicitly set None.
- Updating created_at would rewrite history; SQL must omit it.
- result/error cleanup would violate the requested raw storage rule.
- Service must verify Step existence without changing its state.
- Nullable datetime conversion must avoid calling fromisoformat on None.
