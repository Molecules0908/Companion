# Task Planning Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add immutable, SQLite-backed TaskStep tracking and user-isolated Task Step tools.

**Architecture:** TaskService creates and replaces TaskStep snapshots through an extended TaskStore Protocol. SQLiteTaskStore persists them in a separate table, while two Tool adapters validate parent Task ownership through ToolExecutionContext.

**Tech Stack:** Python 3.12 dataclasses and Enum, sqlite3, pytest, existing Tool System

---

## File Map

- Create `app/core/task/step_state.py`: TaskStepStatus string Enum.
- Create `app/core/task/step.py`: immutable TaskStep snapshot.
- Modify `app/core/task/__init__.py`: export new core types.
- Modify `app/modules/task/store.py`: extend the structural Protocol.
- Modify `app/modules/task/service.py`: add Step business operations.
- Modify `app/modules/task/sqlite_store.py`: create and operate on task_steps.
- Modify `app/plugins/tools/task.py`: serialize Steps and add Create/List tools.
- Modify `app/core/runtime/builder.py`: register both Step tools.
- Create `tests/test_task_steps.py`: core and Service behavior.
- Create `tests/test_task_step_sqlite_store.py`: persistence behavior.
- Create `tests/test_task_step_tools.py`: Tool behavior and isolation.
- Modify `tests/test_runtime_agent.py`: Builder discovery expectations.

### Task 1: TaskStep core model and Service contract

**Files:** core Task files, TaskStore, TaskService, `tests/test_task_steps.py`, and the Service fake.

- [ ] Write tests for enum values, frozen snapshots, UUID defaults,
  UTC-aware times, create/list/update/delete, missing Step errors, and
  created-time preservation.
- [ ] Run `uv run pytest tests/test_task_steps.py -q`; expect import
  failure because TaskStep does not exist.
- [ ] Implement TaskStepStatus and TaskStep using the existing Task
  model's UUID and UTC factory pattern; export both types.
- [ ] Extend TaskStore with `save_step`, `get_step`, `get_steps`,
  `update_step`, and `delete_steps`.
- [ ] Extend the Service test Fake with a Step dictionary and ordered
  retrieval.
- [ ] Implement Service methods. `update_step_status` must call
  `get_step`, raise `KeyError` on None, call `replace`, then
  `update_step`.
- [ ] Re-run model/Service tests; expect GREEN.

### Task 2: SQLite Step persistence

**Files:** `app/modules/task/sqlite_store.py` and `tests/test_task_step_sqlite_store.py`.

- [ ] Write real tmp_path database tests for save/get, unknown get,
  cross-instance recovery, ascending order, duplicate IDs, update,
  missing update, created-time preservation, UTC restoration, and
  delete-by-task.
- [ ] Run `uv run pytest tests/test_task_step_sqlite_store.py -q`;
  expect missing methods/table failures.
- [ ] Add the exact task_steps schema without foreign keys, cascade, or
  uniqueness beyond the primary key.
- [ ] Add parameterized CRUD and row conversion. Serialize order to an
  SQLite INTEGER and timestamps with the existing UTC helper.
- [ ] Run Store tests and existing Task SQLite tests; expect GREEN.

### Task 3: Task Step tools

**Files:** `app/plugins/tools/task.py` and `tests/test_task_step_tools.py`.

- [ ] Write tests for both strict schemas, injected Context identity,
  JSON-safe create/list results, order, forged user handling, missing
  context, and cross-user parent access rejection.
- [ ] Run `uv run pytest tests/test_task_step_tools.py -q`; expect
  missing class import failures.
- [ ] Add `_serialize_step`, integer validation that rejects bool, and
  a shared parent ownership check using TaskService and the injected
  ToolExecutionContext.
- [ ] Implement CreateTaskStepTool and ListTaskStepsTool without public
  `user_id` parameters or Runtime/AgentState/SQLite imports.
- [ ] Run Tool tests and existing Task Tool tests; expect GREEN.

### Task 4: Builder registration

**Files:** `app/core/runtime/builder.py`, `tests/test_runtime_agent.py`.

- [ ] Update the existing Builder test first to expect
  `create_task_step` and `list_task_steps`, then run it and observe RED.
- [ ] Register both tools with the existing TaskService and the same
  ToolRegistry used for discovery and ToolExecutor.
- [ ] Re-run Builder tests; expect GREEN.

### Task 5: Verification

- [ ] Run focused tests:
  `uv run pytest tests/test_task_steps.py tests/test_task_step_sqlite_store.py tests/test_task_step_tools.py tests/test_task_tools.py tests/test_runtime_agent.py -q`.
- [ ] Run `uv run pytest`; require zero failures and errors.
- [ ] Run `git diff --check`.
- [ ] Confirm no diff in AgentLoop, AgentController, Runtime,
  AgentContext, Memory, EventBus, or ToolExecutor.
- [ ] Confirm no Planner, decomposition, Scheduler, Workflow,
  Reflection, or execution behavior in changed production files.

## Test Strategy

Use separate RED/GREEN cycles for core and Service, SQLite, Tools, and
Builder. SQLite tests use only tmp_path. Security tests always exercise
ToolExecutionContext and parent Task ownership.

## Risks

- `update_step_status` could mutate persistence directly instead of
  replacing the frozen snapshot; a recording fake will verify the
  required call sequence.
- A Step tool could expose or trust user_id; schemas and forged-input
  tests prevent it.
- Listing without parent ownership validation would leak another
  user's steps.
- SQLite update must omit created_at.
- Python bool is an int subclass; Tool order validation must explicitly
  reject bool.
- A second registry would split discovery and execution; Builder tests
  retain the shared-registry identity assertion.
