# v0.39 Avatar State / Embodied Companion Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a request-scoped AvatarState from the complete AgentContext, return it through Chat/API, and expose it to the existing Vue avatar component.

**Architecture:** Core defines immutable state, Controller Protocol, and a ContextVar output bridge. Orchestrator decides Avatar output after reasoning; ChatService owns bind/read/reset and ChatResult assembly. Frontend normalizes legacy strings and structured AvatarState objects.

**Tech Stack:** Python 3.12, ContextVar, FastAPI/Pydantic, pytest/anyio, Vue 3, Vitest

---

### Task 1: AvatarState and Controller Protocol

**Files:**
- Create: `backend/app/core/avatar/__init__.py`
- Create: `backend/app/core/avatar/models.py`
- Create: `backend/app/core/avatar/controller.py`
- Create: `backend/tests/test_avatar_state.py`

- [ ] Write tests for exact values, invalid values, frozen behavior,
  `default()`, and runtime Protocol conformance.
- [ ] Run `uv run pytest tests/test_avatar_state.py -q --tb=short` and verify
  missing-module RED.
- [ ] Implement the minimal dataclass, validation, default constructor, and
  runtime-checkable Protocol.
- [ ] Run the same command and verify GREEN.

### Task 2: Rule and Mock Controllers

**Files:**
- Create: `backend/app/modules/avatar/__init__.py`
- Create: `backend/app/modules/avatar/rule_controller.py`
- Create: `backend/app/modules/avatar/mock_controller.py`
- Create: `backend/tests/test_avatar_controllers.py`

- [ ] Write tests for happy, tired, anxious, other/no-emotion mappings,
  status always idle, Context recording, and configured exception identity.
- [ ] Run `uv run pytest tests/test_avatar_controllers.py -q --tb=short` and
  verify RED.
- [ ] Implement both Controllers without accessing Memory, Conversation, or
  Knowledge directly.
- [ ] Run the same command and verify GREEN.

### Task 3: AvatarExecutionContext

**Files:**
- Create: `backend/app/core/avatar/execution_context.py`
- Create: `backend/tests/test_avatar_execution_context.py`

- [ ] Write tests for unbound None, bind/get, state update, token reset,
  nested restoration, and two-task asyncio isolation.
- [ ] Run `uv run pytest tests/test_avatar_execution_context.py -q --tb=short`
  and verify RED.
- [ ] Implement a ContextVar containing only frozen AvatarExecutionContext,
  plus bind/get/update/reset functions.
- [ ] Run the same command and verify GREEN.

### Task 4: Orchestrator Decision Bridge

**Files:**
- Modify: `backend/app/core/orchestrator/orchestrator.py`
- Modify: `backend/tests/test_orchestrator_reasoning.py`

- [ ] Write tests proving the Controller receives complete Memory,
  Conversation, Emotion, Knowledge and other AgentContext fields, writes the
  bound output, preserves default when absent, and propagates errors.
- [ ] Run `uv run pytest tests/test_orchestrator_reasoning.py -q --tb=short`
  and verify constructor/behavior RED.
- [ ] Add optional AvatarController, decide after AgentDecision generation,
  and update only a bound request output context.
- [ ] Run the same command and verify GREEN.

### Task 5: ChatResult, ChatService, API, and Builder

**Files:**
- Modify: `backend/app/core/conversation/models.py`
- Modify: `backend/app/modules/conversation/chat.py`
- Modify: `backend/app/api/routes/chat.py`
- Modify: `backend/app/core/runtime/builder.py`
- Modify: `backend/tests/test_conversation_models.py`
- Modify: `backend/tests/test_chat_service.py`
- Modify: `backend/tests/test_api_chat.py`
- Modify: `backend/tests/test_runtime_agent_brain_activation.py`
- Modify: `backend/tests/test_chat_agent_brain_integration.py`

- [ ] Write failing tests for ChatResult default, structured API JSON,
  bind/read/reset on success/error/cancellation, missing Controller default,
  rule mapping in real Chat, concurrent isolation, and Builder assembly.
- [ ] Run the focused files and verify RED.
- [ ] Implement default field, Chat lifecycle bridge, Pydantic response model,
  and one RuleBasedAvatarController in build_runtime.
- [ ] Run the focused files and verify GREEN.

### Task 6: Frontend Contract and Component

**Files:**
- Modify: `frontend/src/api/chat.js`
- Modify: `frontend/src/components/ChatPanel.vue`
- Modify: `frontend/src/components/CompanionAvatar.vue`
- Modify: `frontend/src/App.vue`
- Modify: `frontend/tests/chat.spec.js`
- Modify: `frontend/tests/ChatPanel.spec.js`
- Modify: `frontend/tests/CompanionAvatar.spec.js`
- Modify: `frontend/tests/App.spec.js`

- [ ] Write failing tests for snake-to-camel API mapping, backend success
  state, thinking lifecycle, failure default, legacy string input, structured
  input, data attributes, and idle image fallback.
- [ ] Run `npm test -- --run` and verify expected RED failures.
- [ ] Implement normalized AvatarState objects while retaining string
  compatibility and existing assets.
- [ ] Run frontend tests and verify GREEN.

### Task 7: Complete Verification

- [ ] Run `uv run pytest -q --tb=short` from backend.
- [ ] Run `npm test -- --run` and `npm run build` from frontend.
- [ ] Run `git diff --check`.
- [ ] Confirm no changes to Runtime class, Container, AgentLoop, AgentContext,
  persistence schemas, Memory, Conversation storage, or Knowledge storage.
- [ ] Confirm no Live2D, Unity, ROS, robot-control, animation, or new image
  asset implementation.
