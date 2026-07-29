# User & Memory Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist immutable, user-isolated MemoryItems in SQLite while preserving the Agent's MemoryProvider contract.

**Architecture:** Core owns User and MemoryItem snapshots. MemoryService depends on a MemoryStore Protocol implemented by in-memory and SQLite adapters; Builder selects SQLite and keeps the existing Provider boundary.

**Tech Stack:** Python 3.12 dataclasses and Protocol, sqlite3, pytest

---

## File Map

- Create `app/core/user/models.py` and `app/core/user/__init__.py`.
- Create `app/core/memory/models.py` and `app/core/memory/__init__.py`.
- Replace `app/modules/memory/store.py` concrete class with Protocol.
- Create `app/modules/memory/in_memory_store.py`.
- Create `app/modules/memory/sqlite_store.py`.
- Modify `app/modules/memory/service.py` for CRUD and compatibility.
- Modify `app/modules/memory/provider.py` for system user forwarding.
- Modify `app/core/config/settings.py` for Memory database path.
- Modify `app/core/runtime/builder.py` for SQLite production wiring.
- Add model, Store, Service, Provider, Settings, Builder, and Runtime
  persistence tests.

### Task 1: Core Models RED/GREEN

- [ ] Add tests for UUID4 defaults, UTC-aware times, keyword-only
  construction, and frozen reassignment.
- [ ] Run model tests and verify missing-package failures.
- [ ] Add User and MemoryItem plus package exports.
- [ ] Re-run model tests and verify GREEN.

### Task 2: Store Protocol and Implementations RED/GREEN

- [ ] Add shared behavior tests for save, get, strict user listing,
  duplicate-key newest find, update, and missing values.
- [ ] Add SQLite tests for cross-instance recovery and UTC restoration.
- [ ] Run Store tests and verify missing implementation failures.
- [ ] Convert MemoryStore to Protocol and implement
  InMemoryMemoryStore and SQLiteMemoryStore.
- [ ] Re-run Store tests and verify GREEN.

### Task 3: Service and Compatibility RED/GREEN

- [ ] Add Fake Protocol tests for CRUD, KeyError/None semantics,
  immutable replace updates, and protected fields.
- [ ] Add remember/recall tests for default and explicit users,
  key/value substring matching, ordering, and isolation.
- [ ] Run Service tests and verify failures against the legacy API.
- [ ] Implement CRUD and compatibility methods without concrete Store
  imports.
- [ ] Re-run Service tests and verify GREEN.

### Task 4: Provider RED/GREEN

- [ ] Update Provider tests to store explicit-user memory and assert
  exact `user_id` forwarding plus no default leakage.
- [ ] Run Provider tests and verify failure with the legacy forwarding.
- [ ] Change Provider to call `recall(query, user_id=user_id)`.
- [ ] Re-run Provider tests and verify GREEN.

### Task 5: Settings and Builder RED/GREEN

- [ ] Add Settings tests for default and environment Memory paths.
- [ ] Add Builder tests requiring SQLiteMemoryStore and distinct Task
  and Memory paths.
- [ ] Add Runtime rebuild test that writes through MemoryService,
  rebuilds with the same path, and retrieves through MemoryProvider.
- [ ] Run tests and verify missing configuration/wiring failures.
- [ ] Add `memory_database_path` and wire the existing MemoryService and
  Provider to SQLiteMemoryStore.
- [ ] Re-run Builder and Runtime tests and verify GREEN.

### Task 6: Regression and Boundary Verification

- [ ] Run focused Memory, Agent, Task, Execution, Planning, and Action
  tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm MemoryService imports only MemoryItem, MemoryStore,
  dataclasses, and datetime.
- [ ] Confirm Task database files and prohibited subsystems have no
  v0.24 edits.

## Risks

- Retaining the old concrete MemoryStore name would prevent Protocol
  substitution and hide production wiring mistakes.
- Compatibility recall without user filtering would leak data.
- Generating a second ID for remember's key would violate the approved
  mapping.
- Relying on insertion order instead of timestamps would break newest
  duplicate-key lookup.
- Sharing Task and Memory paths would merge persistence boundaries.
- Existing dirty Builder changes require additive edits only.
