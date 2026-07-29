# Conversation Interaction Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist user conversations and expose an Agent-backed POST `/chat` entry point.

**Architecture:** Conversation Core owns immutable messages, ConversationService depends on a Store Protocol, and ChatService coordinates that Service with the existing AgentController. Cached application-container providers give FastAPI one shared dependency graph.

**Tech Stack:** Python 3.12 dataclasses and Protocol, sqlite3, FastAPI dependency injection, pytest/AnyIO

---

## File Map

- Create `app/core/conversation/models.py` and package exports.
- Create `app/modules/conversation/store.py`,
  `sqlite_store.py`, `service.py`, and `chat.py`.
- Modify Settings, Builder, and application container.
- Modify the chat route to use ChatService dependency injection and
  return `reply`.
- Add focused model, Store, Service, ChatService, Builder, Container,
  and API tests.
- Extend the test database isolation fixture for Conversation.

### Task 1: Conversation Model RED/GREEN

- [ ] Write UUID, UTC, frozen, legal-role, and invalid-role tests.
- [ ] Run the model test and verify missing-package RED.
- [ ] Implement ConversationMessage and exports.
- [ ] Re-run and verify GREEN.

### Task 2: Store and Service RED/GREEN

- [ ] Write SQLite persistence, cross-instance, strict-user, limit,
  stable-order, and invalid-history tests.
- [ ] Write Service creation, ascending-history, and non-positive-limit
  short-circuit tests using a Fake Store.
- [ ] Run and verify missing implementation RED.
- [ ] Implement Protocol, SQLite Store, and Service.
- [ ] Re-run and verify GREEN.

### Task 3: ChatService RED/GREEN

- [ ] Write recording Controller tests for successful two-message
  persistence, exact parameters, UUID conversation ID, and reply.
- [ ] Write failure test requiring preserved user message, absent
  assistant message, and original exception propagation.
- [ ] Run and verify missing ChatService RED.
- [ ] Implement minimal asynchronous ChatService.
- [ ] Re-run and verify GREEN.

### Task 4: Configuration, Builder, Container, and API RED/GREEN

- [ ] Write Settings tests for default and environment paths.
- [ ] Write Builder/Container tests for SQLite wiring and exact existing
  AgentController reuse.
- [ ] Update API test to require `{"reply": ...}` through dependency
  override.
- [ ] Run and verify configuration/wiring/response RED.
- [ ] Add Settings field, Builder factory, cached container providers,
  and FastAPI dependency route.
- [ ] Extend test tmp-path isolation and re-run focused tests GREEN.

### Task 5: Verification

- [ ] Run focused Conversation, Agent, Runtime, Memory, Task, Execution,
  Planning, and Action tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm Conversation databases remain independent.
- [ ] Confirm prohibited production modules have no v0.25 changes.

## Risks

- Reusing Runtime.agent_chat would introduce a Runtime dependency and
  violate the approved ChatService boundary.
- Eager container construction would create real default databases
  during test collection.
- Reversing all messages before applying LIMIT would return the oldest
  rather than most recent history.
- Catching Agent errors would violate failure identity.
- Creating ChatService with a new Runtime would duplicate the Agent
  graph.
