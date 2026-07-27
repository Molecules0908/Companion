# v0.24 User & Memory Foundation Design

## Goal

Add persistent, user-isolated long-term memory while preserving the
existing MemoryProvider path used by the Agent.

## Core Models

`app/core/user/models.py` defines User as a frozen, keyword-only
dataclass with a default UUID4 `user_id`, `display_name`, and default
UTC-aware `created_at`.

`app/core/memory/models.py` defines MemoryItem as a frozen, keyword-only
dataclass with `user_id`, `key`, `value`, `category`, default UUID4
`memory_id`, and default UTC-aware `created_at` and `updated_at`.

MemoryItem is an immutable snapshot. It has no database or service
dependency.

## Store Architecture

```text
MemoryStore Protocol
        |
        +-- InMemoryMemoryStore
        +-- SQLiteMemoryStore
```

`app/modules/memory/store.py` contains only the Protocol:

- `save(memory)`
- `get(memory_id)`
- `list_by_user(user_id)`
- `find(user_id, key)`
- `update(memory)`

InMemoryMemoryStore is the Fake/test implementation. SQLiteMemoryStore
is the production implementation and contains persistence only.

## SQLite Schema

SQLiteMemoryStore uses an independent database and one table:

```sql
CREATE TABLE IF NOT EXISTS memory_items (
    memory_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    key TEXT NOT NULL,
    value TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
```

All SQL is parameterized. Times are stored as UTC ISO 8601 and restored
as UTC-aware datetime values.

`list_by_user` filters by user and orders by `created_at DESC`.
`find` filters by both user and exact key, orders by `created_at DESC`,
and returns the first row. Duplicate keys are allowed; no composite
unique constraint is added.

The Store does not perform MemoryService business operations.

## MemoryService

MemoryService depends only on MemoryStore Protocol and exposes:

- `create_memory(user_id, key, value, category)`
- `get_memory(memory_id)`
- `list_memories(user_id)`
- `find_memory(user_id, key)`
- `update_memory(memory_id, value, category)`

Missing get and update operations raise `KeyError(memory_id)`. Missing
find returns `None`.

Update performs `get -> dataclasses.replace -> store.update`.
`memory_id`, `user_id`, `key`, and `created_at` remain unchanged;
`value`, `category`, and UTC `updated_at` are replaced.

The Service has no SQLite, Runtime, Agent, Task, or Execution
dependency.

## Compatibility API and Provider

MemoryService retains:

```python
remember(content: str, user_id: str = "default") -> MemoryItem
recall(keyword: str, user_id: str = "default") -> list[str]
```

`remember` creates a general-category MemoryItem. It generates the
MemoryItem first and uses that same `memory_id` as its key.

`recall` obtains only the specified user's items and returns values
whose key or value contains the keyword case-insensitively. It never
includes another user's data, including `"default"` data.

InMemoryMemoryProvider keeps its existing public MemoryProvider
contract and calls `service.recall(query, user_id=user_id)`. The
Provider never derives identity from query content.

## Configuration and Builder

Settings adds `memory_database_path`, loaded from
`MEMORY_DATABASE_PATH` with default `data/memory.db`.

Task continues to use `TASK_DATABASE_PATH` and `data/task.db`. Memory
and Task do not share paths, schemas, Stores, or Services.

Builder constructs:

```text
SQLiteMemoryStore(settings.memory_database_path)
        |
MemoryService
        |
InMemoryMemoryProvider
        |
ConversationOrchestrator
```

The Provider class name remains for compatibility; its backing Store is
SQLite in production. AgentLoop, AgentController, Runtime, and
Orchestrator continue to depend on MemoryProvider rather than the
Service or Store.

## Tests

- User and MemoryItem: UUID4, UTC-aware defaults, frozen assignment.
- In-memory Store: Protocol behavior, user filtering, duplicate-key
  newest selection, and updates.
- SQLite Store: CRUD, parameterized behavior, user isolation, ordering,
  duplicate keys, time restoration, and cross-instance persistence.
- Service: Protocol Fake injection, CRUD, missing semantics, immutable
  update, and protected fields.
- Compatibility: default user, explicit users, substring matching, and
  no cross-user/default leakage.
- Provider: exact system `user_id` forwarding.
- Settings/Builder: independent paths and SQLite production wiring.
- Runtime rebuild: same Memory path restores values without affecting
  Task database.
- Full regression: Task, Execution, Planning, Action, and Agent paths.

## Boundaries

This phase does not modify Task, ExecutionEngine, TaskExecutionLoop,
Planner, ActionResolver, AgentLoop, AgentController, or Runtime. It adds
no Embedding, vector database, RAG, LLM memory extraction, face
recognition, or emotion recognition.

Existing uncommitted v0.20-v0.23 changes remain the baseline and are not
reset, restored, cleaned, or overwritten.
