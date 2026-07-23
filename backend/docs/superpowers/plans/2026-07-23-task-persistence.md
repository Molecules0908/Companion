# Task Persistence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist Task snapshots in a dedicated SQLite database and restore them after store or runtime reconstruction.

**Architecture:** `TaskService` depends on a structural `TaskStore` protocol. `SQLiteTaskStore` implements that contract with parameterized `sqlite3` operations, while the runtime builder selects the SQLite implementation using `Settings.task_database_path`.

**Tech Stack:** Python 3.12, standard-library `sqlite3`, dataclasses, typing Protocol, pytest

---

## File Map

- Modify `app/modules/task/store.py`: replace the concrete in-memory store with the `TaskStore` protocol.
- Modify `app/modules/task/service.py`: handle the protocol's optional `get` result without importing persistence code.
- Create `app/modules/task/sqlite_store.py`: schema creation, row conversion, and SQLite CRUD.
- Modify `app/core/config/settings.py`: add `task_database_path` and `TASK_DATABASE_PATH` loading.
- Modify `app/core/runtime/builder.py`: inject `SQLiteTaskStore` into `TaskService`.
- Modify `tests/test_task_service.py`: use an in-memory fake implementing the protocol.
- Create `tests/test_task_sqlite_store.py`: verify SQLite store behavior and persistence.
- Create `tests/test_task_persistence_integration.py`: verify task survival across runtime reconstruction.

No other production files are in scope.

### Task 1: Define the TaskStore boundary

**Files:**
- Modify: `app/modules/task/store.py`
- Modify: `app/modules/task/service.py`
- Modify: `tests/test_task_service.py`

- [ ] **Step 1: Replace direct TaskStore construction in tests with a fake**

Define `FakeTaskStore` inside `tests/test_task_service.py` with a
`dict[str, Task]`, exact user filtering, duplicate-save rejection,
optional `get`, checked `update`, and idempotent `delete`. Keep all
existing TaskService behavior tests.

- [ ] **Step 2: Add missing-task service tests**

```python
def test_get_missing_task_raises_key_error():
    service = make_service()
    with pytest.raises(KeyError, match="missing"):
        service.get_task("missing")


def test_update_missing_task_raises_key_error():
    service = make_service()
    with pytest.raises(KeyError, match="missing"):
        service.update_status("missing", TaskStatus.RUNNING)
```

- [ ] **Step 3: Run tests and verify RED**

Run:

```powershell
uv run pytest tests/test_task_service.py -q
```

Expected: failures because `TaskService.get_task` and `update_status`
do not handle `None`.

- [ ] **Step 4: Convert TaskStore to a Protocol**

```python
from typing import Protocol
from app.core.task.models import Task


class TaskStore(Protocol):
    def save(self, task: Task) -> None: ...
    def get(self, task_id: str) -> Task | None: ...
    def list_by_user(self, user_id: str) -> list[Task]: ...
    def update(self, task: Task) -> None: ...
    def delete(self, task_id: str) -> None: ...
```

- [ ] **Step 5: Add TaskService's missing-task guard**

Add a private helper that calls `self.store.get(task_id)` and raises
`KeyError(task_id)` when it returns `None`. Use it from `get_task` and
`update_status`. Do not import `sqlite3` or `SQLiteTaskStore`.

- [ ] **Step 6: Run Task service tests and verify GREEN**

Run:

```powershell
uv run pytest tests/test_task_service.py -q
```

Expected: all TaskService tests pass.

### Task 2: Implement SQLiteTaskStore by TDD

**Files:**
- Create: `app/modules/task/sqlite_store.py`
- Create: `tests/test_task_sqlite_store.py`

- [ ] **Step 1: Write store tests before production code**

Create real-database tests using `tmp_path / "task.db"` for:

- `save` followed by `get` reconstructs every field;
- a second store using the same path reads the saved Task;
- unknown `get` returns `None`;
- exact `user_id` filtering excludes other users and sorts newest first;
- `update` persists status and `updated_at` while preserving stored
  `created_at`;
- updating an unknown identifier raises `KeyError`;
- duplicate `save` raises `sqlite3.IntegrityError` and retains the first
  row;
- `delete` makes `get` return `None`;
- restored `created_at` and `updated_at` are UTC-aware.

- [ ] **Step 2: Run tests and verify RED**

Run:

```powershell
uv run pytest tests/test_task_sqlite_store.py -q
```

Expected: collection fails because
`app.modules.task.sqlite_store.SQLiteTaskStore` does not exist.

- [ ] **Step 3: Implement schema setup and conversion**

Create `SQLiteTaskStore` with:

```python
class SQLiteTaskStore:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()
```

Use `sqlite3.connect(self.database_path)` as a short-lived context
manager. Create the exact `tasks` schema from the design. Serialize
timestamps after normalizing them to UTC. Deserialize with
`datetime.fromisoformat(...).astimezone(UTC)` and reconstruct
`TaskStatus(row["status"])`.

- [ ] **Step 4: Implement parameterized CRUD**

Use plain parameterized `INSERT` for `save`; `SELECT ... WHERE task_id =
?` for `get`; `SELECT ... WHERE user_id = ? ORDER BY created_at DESC`
for listing; an `UPDATE` that omits `created_at`; and `DELETE ... WHERE
task_id = ?`. Check `cursor.rowcount` in `update` and raise
`KeyError(task.task_id)` when it is zero.

- [ ] **Step 5: Run store tests and verify GREEN**

Run:

```powershell
uv run pytest tests/test_task_sqlite_store.py -q
```

Expected: all SQLite Task store tests pass.

### Task 3: Add configuration and production wiring

**Files:**
- Modify: `app/core/config/settings.py`
- Modify: `app/core/runtime/builder.py`
- Create: `tests/test_task_persistence_integration.py`

- [ ] **Step 1: Write the runtime reconstruction test**

Use `monkeypatch.setenv("TASK_DATABASE_PATH", str(tmp_path /
"task.db"))`, build a first runtime, create a Task through
`first.orchestrator.task_service`, release the first runtime, build a
second runtime, and retrieve the same task through
`second.orchestrator.task_service`. Assert the complete snapshot and
status are preserved.

- [ ] **Step 2: Run integration test and verify RED**

Run:

```powershell
uv run pytest tests/test_task_persistence_integration.py -q
```

Expected: failure because the builder still tries to instantiate the
`TaskStore` protocol or because no task database configuration exists.

- [ ] **Step 3: Add task database configuration**

Add `task_database_path: str = "data/task.db"` to `Settings` and load it
in `get_settings` with:

```python
task_database_path=os.getenv(
    "TASK_DATABASE_PATH",
    "data/task.db",
)
```

- [ ] **Step 4: Wire SQLiteTaskStore**

Import `SQLiteTaskStore` in `app/core/runtime/builder.py` and replace
`TaskStore()` with:

```python
task_store = SQLiteTaskStore(
    settings.task_database_path
)
task_service = TaskService(task_store)
```

Do not change Runtime or any prohibited module.

- [ ] **Step 5: Run integration test and verify GREEN**

Run:

```powershell
uv run pytest tests/test_task_persistence_integration.py -q
```

Expected: the task survives the second `build_runtime()` call.

### Task 4: Regression and architecture verification

**Files:**
- Verify only; no new production scope.

- [ ] **Step 1: Run focused Task tests**

```powershell
uv run pytest tests/test_task_models.py tests/test_task_service.py tests/test_task_sqlite_store.py tests/test_task_persistence_integration.py -q
```

Expected: all focused tests pass.

- [ ] **Step 2: Run the complete suite**

```powershell
uv run pytest
```

Expected: zero failures and zero errors.

- [ ] **Step 3: Check the dependency boundary**

Inspect imports and confirm:

- `app/modules/task/service.py` imports only Task core types and
  `TaskStore`, never `sqlite3` or `SQLiteTaskStore`;
- `app/core/task/models.py` and `state.py` are unchanged;
- Memory, AgentLoop, AgentController, Runtime, AgentContext, Tool System,
  and EventBus have no phase-specific diff;
- no planner, scheduler, worker, queue, retry, task step, dependency, or
  execution logic was introduced.

- [ ] **Step 4: Review filesystem isolation**

Confirm every SQLite test uses `tmp_path` and no test creates or changes
`data/task.db`.

## Test Strategy

The cycle is strict red-green-refactor: service contract tests first,
then SQLite behavior tests, then runtime reconstruction. Focused tests
run after each minimal implementation; the complete suite is the final
gate.

## Risks

- The worktree already contains uncommitted Task and Builder work.
  Changes must be narrow and preserve unrelated edits.
- SQLite returns naive datetimes only if conversion is incomplete;
  reconstruction must explicitly normalize to `UTC`.
- An `UPDATE` statement that includes `created_at` would violate
  immutable snapshot history; it must omit that column.
- Loading dotenv and environment settings repeatedly can affect the
  integration test; `monkeypatch` must set the database path before each
  runtime build.
- The default relative database path depends on the process working
  directory; production wiring must pass the setting unchanged, while
  tests always use an absolute temporary path.
