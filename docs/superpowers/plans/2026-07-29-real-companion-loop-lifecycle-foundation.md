# Real Companion Loop Lifecycle Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an immutable, request-scoped Avatar lifecycle trace covering listening, thinking, speaking, and idle while preserving the existing HTTP and AvatarState contracts.

**Architecture:** Core Avatar defines the lifecycle enum/event and a ContextVar-backed immutable snapshot. ChatService owns transitions across the request boundary, returns the captured tuple through an internal ChatResult field, and always resets the context. The API intentionally omits the trace; the frontend continues local request-state handling while normalizing lifecycle separately from expression/action.

**Tech Stack:** Python 3.12 dataclasses, Enum, ContextVar, asyncio, pytest/AnyIO, FastAPI/Pydantic, Vue 3 Composition API, Vitest, Vue Test Utils.

---

### Task 1: Lifecycle Domain Model

**Files:**
- Create: `backend/app/core/avatar/lifecycle.py`
- Modify: `backend/app/core/avatar/__init__.py`
- Create: `backend/tests/test_avatar_lifecycle.py`

- [ ] **Step 1: Write failing model tests**

```python
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.core.avatar import (
    AvatarLifecycleEvent,
    AvatarLifecycleState,
)


def test_lifecycle_state_string_values():
    assert [state.value for state in AvatarLifecycleState] == [
        "listening", "thinking", "speaking", "idle",
    ]


def test_lifecycle_event_defaults_to_utc_and_is_frozen():
    event = AvatarLifecycleEvent(
        state=AvatarLifecycleState.LISTENING,
    )
    assert event.created_at.tzinfo is UTC
    with pytest.raises(FrozenInstanceError):
        event.state = AvatarLifecycleState.IDLE


@pytest.mark.parametrize(
    "created_at",
    [
        datetime(2026, 1, 1),
        datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=8))),
    ],
)
def test_lifecycle_event_rejects_non_utc_datetime(created_at):
    with pytest.raises(ValueError, match="UTC-aware"):
        AvatarLifecycleEvent(
            state=AvatarLifecycleState.IDLE,
            created_at=created_at,
        )
```

- [ ] **Step 2: Run the model tests and verify RED**

Run: `cd backend && uv run pytest tests/test_avatar_lifecycle.py -q --tb=short`

Expected: collection fails because the lifecycle types do not exist.

- [ ] **Step 3: Implement the enum and immutable event**

```python
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


class AvatarLifecycleState(str, Enum):
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    IDLE = "idle"


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class AvatarLifecycleEvent:
    state: AvatarLifecycleState
    created_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if (
            self.created_at.tzinfo is None
            or self.created_at.utcoffset() != UTC.utcoffset(self.created_at)
        ):
            raise ValueError("created_at must be a UTC-aware datetime")
```

Export both types from `app.core.avatar`.

- [ ] **Step 4: Run the model tests and verify GREEN**

Run: `cd backend && uv run pytest tests/test_avatar_lifecycle.py -q --tb=short`

Expected: all lifecycle model tests pass.

### Task 2: Immutable Lifecycle ContextVar

**Files:**
- Create: `backend/app/core/avatar/lifecycle_context.py`
- Modify: `backend/app/core/avatar/__init__.py`
- Create: `backend/tests/test_avatar_lifecycle_context.py`

- [ ] **Step 1: Write failing context tests**

Test that:

```python
initial = AvatarLifecycleContext(
    current_state=AvatarLifecycleState.IDLE,
)
token = bind_avatar_lifecycle_context(initial)
transition_avatar_lifecycle(AvatarLifecycleState.LISTENING)
first = get_avatar_lifecycle_context()
transition_avatar_lifecycle(AvatarLifecycleState.THINKING)
second = get_avatar_lifecycle_context()

assert initial.events == ()
assert first.events != second.events
assert tuple(event.state for event in second.events) == (
    AvatarLifecycleState.LISTENING,
    AvatarLifecycleState.THINKING,
)
reset_avatar_lifecycle_context(token)
assert get_avatar_lifecycle_context() is None
```

Add an AnyIO test using `asyncio.gather()` where two tasks transition through
different state sequences and each observes only its own tuple. Also test that
transitioning while unbound is a no-op.

- [ ] **Step 2: Run the context tests and verify RED**

Run: `cd backend && uv run pytest tests/test_avatar_lifecycle_context.py -q --tb=short`

Expected: collection fails because the context API does not exist.

- [ ] **Step 3: Implement snapshot replacement**

```python
@dataclass(frozen=True, kw_only=True)
class AvatarLifecycleContext:
    current_state: AvatarLifecycleState
    events: tuple[AvatarLifecycleEvent, ...] = ()


def transition_avatar_lifecycle(state: AvatarLifecycleState) -> None:
    current = _avatar_lifecycle_context.get()
    if current is None:
        return
    event = AvatarLifecycleEvent(state=state)
    _avatar_lifecycle_context.set(
        AvatarLifecycleContext(
            current_state=state,
            events=(*current.events, event),
        )
    )
```

Provide bind/get/reset functions using the ContextVar token.

- [ ] **Step 4: Run the context tests and verify GREEN**

Run: `cd backend && uv run pytest tests/test_avatar_lifecycle_context.py -q --tb=short`

Expected: all context and concurrency tests pass.

### Task 3: ChatResult Compatibility

**Files:**
- Modify: `backend/app/core/conversation/models.py`
- Modify: `backend/tests/test_conversation_models.py`
- Modify: `backend/tests/test_api_chat.py`

- [ ] **Step 1: Write failing ChatResult tests**

Assert that an old two-field construction produces `lifecycle_events == ()`,
that an explicit event tuple is preserved, and that `POST /chat` JSON still
contains only `reply`, `conversation_id`, and `avatar_state`.

- [ ] **Step 2: Run tests and verify RED**

Run: `cd backend && uv run pytest tests/test_conversation_models.py tests/test_api_chat.py -q --tb=short`

Expected: ChatResult has no lifecycle field.

- [ ] **Step 3: Add the compatible tuple field**

```python
lifecycle_events: tuple[AvatarLifecycleEvent, ...] = ()
```

Do not add the field to `ChatResponse`.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `cd backend && uv run pytest tests/test_conversation_models.py tests/test_api_chat.py -q --tb=short`

Expected: model and API compatibility tests pass.

### Task 4: ChatService Successful Lifecycle

**Files:**
- Modify: `backend/app/modules/conversation/chat.py`
- Modify: `backend/tests/test_chat_service.py`

- [ ] **Step 1: Write a failing successful-order test**

Execute ChatService with recording fakes and assert:

```python
assert tuple(event.state for event in result.lifecycle_events) == (
    AvatarLifecycleState.LISTENING,
    AvatarLifecycleState.THINKING,
    AvatarLifecycleState.SPEAKING,
    AvatarLifecycleState.IDLE,
)
assert get_avatar_lifecycle_context() is None
```

Have the fake Agent inspect the bound context and verify it observes
`THINKING`.

- [ ] **Step 2: Run the test and verify RED**

Run: `cd backend && uv run pytest tests/test_chat_service.py -q --tb=short`

Expected: result has an empty lifecycle tuple and no bound lifecycle context.

- [ ] **Step 3: Implement ChatService lifecycle ownership**

After persisting the user message, bind an IDLE/empty lifecycle context and
transition to LISTENING. Transition to THINKING immediately before
`AgentController.run`, to SPEAKING after it returns, and to IDLE after saving
the assistant message. Capture the tuple before reset and pass it to
ChatResult.

- [ ] **Step 4: Run the test and verify GREEN**

Run: `cd backend && uv run pytest tests/test_chat_service.py -q --tb=short`

Expected: successful lifecycle and existing ChatService tests pass.

### Task 5: ChatService Failure and Cancellation Lifecycle

**Files:**
- Modify: `backend/app/modules/conversation/chat.py`
- Modify: `backend/tests/test_chat_service.py`

- [ ] **Step 1: Write failing failure-path tests**

Use recording references captured inside fakes to assert:

- pre-processing failure: LISTENING, IDLE;
- Agent failure: LISTENING, THINKING, IDLE;
- cancellation: LISTENING, THINKING, IDLE;
- assistant persistence failure: LISTENING, THINKING, SPEAKING, IDLE.

For every path assert the original exception object propagates and the
ContextVar is reset.

- [ ] **Step 2: Run tests and verify RED**

Run: `cd backend && uv run pytest tests/test_chat_service.py -q --tb=short`

Expected: IDLE is absent on one or more exceptional paths.

- [ ] **Step 3: Implement exactly-once IDLE cleanup**

Wrap all processing after bind in `try/finally`. In `finally`, transition to
IDLE only when the current state is not already IDLE, capture the final
snapshot for the success return path, and reset the token. Do not catch or
replace exceptions.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `cd backend && uv run pytest tests/test_chat_service.py -q --tb=short`

Expected: all success, failure, and cancellation tests pass.

### Task 6: Frontend Lifecycle/Expression/Action Normalization

**Files:**
- Modify: `frontend/src/components/CompanionAvatar.vue`
- Modify: `frontend/tests/CompanionAvatar.spec.js`
- Verify: `frontend/src/components/ChatPanel.vue`
- Verify: `frontend/tests/ChatPanel.spec.js`

- [ ] **Step 1: Write failing component tests**

Add a structured prop case containing:

```javascript
{
  lifecycle: "thinking",
  status: "idle",
  expression: "happy",
  action: "wave",
}
```

Assert `data-avatar-lifecycle="thinking"` while expression and action remain
`happy` and `wave`. Assert legacy `"thinking"` maps to lifecycle thinking with
neutral/none fallback.

- [ ] **Step 2: Run tests and verify RED**

Run: `cd frontend && npm test -- --run tests/CompanionAvatar.spec.js tests/ChatPanel.spec.js`

Expected: lifecycle is not separately exposed.

- [ ] **Step 3: Normalize the separate presentation dimensions**

Add a `lifecycle` normalized field. For legacy strings, use the string as the
lifecycle. For structured values, prefer `lifecycle`, then `status`, then
`idle`. Keep image lookup on the lifecycle with idle fallback and preserve the
existing expression/action attributes.

- [ ] **Step 4: Run tests and verify GREEN**

Run: `cd frontend && npm test -- --run tests/CompanionAvatar.spec.js tests/ChatPanel.spec.js`

Expected: component tests pass and ChatPanel still emits local thinking,
backend AvatarState on success, and the default AvatarState on failure.

### Task 7: Full Regression and Build

**Files:**
- Verify all v0.40 files

- [ ] **Step 1: Run backend regression**

Run: `cd backend && uv run pytest -q --tb=short`

Expected: all tests pass; the real GLM test may skip without an API key.

- [ ] **Step 2: Run frontend regression**

Run: `cd frontend && npm test -- --run`

Expected: all Vitest suites pass.

- [ ] **Step 3: Run production build**

Run: `cd frontend && npm run build`

Expected: Vite exits with status 0.

- [ ] **Step 4: Check patch integrity and scope**

Run: `git diff --check`

Expected: exit status 0. Confirm no Memory, Conversation storage, Knowledge,
Runtime class, AgentLoop, SSE, WebSocket, streaming, Live2D, Unity, or robot
control changes were introduced.
