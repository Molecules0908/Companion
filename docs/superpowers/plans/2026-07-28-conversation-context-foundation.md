# v0.35 Conversation Context Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist explicit conversation IDs and inject the current user's recent prior-turn history into AgentBrain.

**Architecture:** A shared ConversationService backs ChatService writes and StoredConversationProvider reads. AgentState carries the current message ID so the Provider can exclude it exactly, while the frontend retains the API-returned conversation ID locally.

**Tech Stack:** Python 3.12, SQLite, frozen dataclasses, Protocol, FastAPI, Vue 3, Vitest, pytest

---

### Task 1: Conversation domain and SQLite migration

- [ ] Add failing tests for generated/explicit `conversation_id`, frozen
  ChatResult, new-schema NOT NULL column, cross-instance persistence, and
  migration of a manually created legacy table.
- [ ] Run the model/Store tests and verify RED.
- [ ] Add `conversation_id` to ConversationMessage and implement ChatResult.
- [ ] Extend save/get serialization.
- [ ] Implement transactional legacy-table rebuild with stable per-user legacy
  IDs and no row loss.
- [ ] Re-run and verify GREEN.

### Task 2: Conversation query and Provider

- [ ] Add failing tests for recent N, old-to-new order, equal-time stability,
  conversation isolation, user isolation, exact excluded message, and
  non-positive limit.
- [ ] Add failing Provider delegation tests.
- [ ] Extend Store Protocol with a dedicated conversation query; retain existing
  user-history API.
- [ ] Add ConversationService `list_conversation_history`.
- [ ] Add Core ConversationProvider Protocol and StoredConversationProvider.
- [ ] Re-run query/Provider tests and verify GREEN.

### Task 3: Agent state, context, Orchestrator, and Prompt

- [ ] Add failing AgentController test for `current_message_id`.
- [ ] Add failing AgentContext default/history tests.
- [ ] Add failing Orchestrator tests for exact Provider arguments and no-provider
  compatibility.
- [ ] Add failing Prompt tests for Recent Conversation, current-message
  separation, empty-history compatibility, Memory coexistence, and no
  unauthorized history.
- [ ] Add compatible fields and controller argument.
- [ ] Inject optional Provider into Orchestrator and read a ten-message window.
- [ ] Format history only when non-empty.
- [ ] Re-run selected tests and verify GREEN without modifying AgentLoop.

### Task 4: ChatService, API, and shared assembly

- [ ] Add failing ChatService tests for generated and continued IDs, matching
  user/assistant IDs, message ID forwarding, and ChatResult.
- [ ] Add failing API tests for omitted/provided request IDs and response ID.
- [ ] Add failing Builder tests proving Runtime Provider and ChatService share
  the same ConversationService.
- [ ] Update ChatService and API contracts.
- [ ] Build Conversation Store/Service/Provider in `build_runtime`.
- [ ] Let `build_chat_service` reuse an optional ConversationService and update
  Container to pass the Runtime instance.
- [ ] Re-run selected backend tests and verify GREEN.

### Task 5: Frontend conversation ID lifecycle

- [ ] Update API tests first to expect optional `conversation_id` serialization
  and `{reply, conversationId}` return.
- [ ] Update ChatPanel tests first to prove first request sends null and second
  sends the returned ID.
- [ ] Run frontend tests and verify RED.
- [ ] Update `api/chat.js` and component-local `conversationId`.
- [ ] Preserve pending, scrolling, errors, keyboard behavior, and avatar events.
- [ ] Re-run frontend tests and verify GREEN.

### Task 6: Full closed-loop verification

- [ ] Extend the two-turn Fake GLM `/chat` test: second Prompt contains first
  user/assistant messages, excludes the current saved message by ID, and
  contains Memory simultaneously.
- [ ] Run `uv run pytest`.
- [ ] Run `npm test -- --run`.
- [ ] Run `npm run build`.
- [ ] Run `git diff --check` for touched files.
- [ ] Report exact results, migration behavior, lifecycle, isolation, and
  architecture boundaries.
