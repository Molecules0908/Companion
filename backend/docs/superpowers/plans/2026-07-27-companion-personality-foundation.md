# Companion Personality Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist one stable Companion profile and inject its latest snapshot into every Agent-backed chat request.

**Architecture:** Companion Core owns the immutable profile and request ContextVar. CompanionService depends on a Store Protocol, ChatService binds profiles around AgentController, and Orchestrator reads the context with legacy personality fallback.

**Tech Stack:** Python 3.12 dataclasses, ContextVar, sqlite3, pytest/AnyIO

---

## File Map

- Create Companion model, execution context, Store Protocol, SQLite
  Store, and Service modules.
- Modify ChatService for profile loading and scoped binding.
- Modify Orchestrator and prompt formatter for context precedence.
- Modify Settings, Builder, Container, and test database isolation.
- Add focused model, Store, Service, context, chat, prompt, and Builder
  tests.

### Task 1: Profile, Store, and Service RED/GREEN

- [ ] Add profile immutability/UUID/UTC tests.
- [ ] Add SQLite persistence/default-order/cross-instance tests.
- [ ] Add Fake Store Service CRUD/replace/missing tests.
- [ ] Run and verify missing Companion modules RED.
- [ ] Implement minimal model, Protocol, SQLite Store, and Service.
- [ ] Re-run and verify GREEN.

### Task 2: Execution Context RED/GREEN

- [ ] Add tests for default absence, bind/reset, nested restoration, and
  asyncio concurrent profile isolation.
- [ ] Run and verify missing context API RED.
- [ ] Implement immutable CompanionExecutionContext and ContextVar token
  helpers.
- [ ] Re-run and verify GREEN.

### Task 3: ChatService RED/GREEN

- [ ] Update success test to require user-save, profile-load,
  context-visible Agent call, reset, assistant-save order.
- [ ] Add missing-profile, Agent-error, and concurrent isolation tests.
- [ ] Run and verify constructor/behavior RED.
- [ ] Add CompanionService and companion ID dependencies plus
  try/finally context binding.
- [ ] Re-run and verify GREEN.

### Task 4: Orchestrator and Prompt RED/GREEN

- [ ] Add formatter test for Name, Personality, and Speaking Style.
- [ ] Add Orchestrator tests for Companion context precedence and legacy
  PersonalityProvider fallback.
- [ ] Run and verify prompt/precedence RED.
- [ ] Read current Companion context in reason and extend formatter.
- [ ] Re-run and verify GREEN.

### Task 5: Settings and Builder RED/GREEN

- [ ] Add independent COMPANION_DATABASE_PATH tests.
- [ ] Update Builder tests to require default JSON mapping, one-time
  bootstrap, stable ID across Store instances, and shared controller.
- [ ] Run and verify missing configuration/wiring RED.
- [ ] Add Settings field, Companion bootstrap in build_chat_service, and
  Container path forwarding.
- [ ] Extend tmp database fixture and re-run GREEN.

### Task 6: Verification

- [ ] Run focused Companion, Conversation, Agent, Runtime, Task, Memory,
  Execution, Planning, and Action tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Confirm ChatService and Context boundaries.
- [ ] Confirm AgentLoop, AgentController, and Runtime have no v0.26
  changes.

## Risks

- Loading only during Builder would make profile updates invisible.
- Failing to reset on cancellation would leak personality across
  requests.
- Recreating a profile on every build would change companion identity.
- Replacing legacy personality unconditionally would break non-chat
  entry points.
- Passing Services through ContextVar would violate request-data-only
  boundaries.
