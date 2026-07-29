# v0.36 Emotion / Companion State Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Detect explicit emotion keywords in the current user message and inject the request-scoped user emotion into Agent prompts without persisting it or replacing Companion emotion.

**Architecture:** Core defines the immutable `EmotionState` and `EmotionDetector` Protocol. Module implementations provide deterministic rule-based and mock detectors. ChatService performs detection and explicitly passes the result through AgentController, AgentState, Orchestrator, and AgentContext to the prompt formatter.

**Tech Stack:** Python 3.12, dataclasses, typing Protocol, pytest, FastAPI integration tests

---

### Task 1: Core Emotion Model and Protocol

**Files:**
- Create: `backend/app/core/emotion/__init__.py`
- Create: `backend/app/core/emotion/models.py`
- Create: `backend/app/core/emotion/detector.py`
- Create: `backend/tests/test_user_emotion_models.py`

- [ ] **Step 1: Write failing model and Protocol tests**

Add tests that construct every supported emotion, assert frozen assignment
fails, reject unsupported emotion values, reject intensity below `0.0` or
above `1.0`, accept both boundaries, and assert a conforming fake satisfies
the runtime-checkable Protocol.

- [ ] **Step 2: Run the model tests and verify RED**

Run:

```powershell
uv run pytest tests/test_user_emotion_models.py -q --tb=short
```

Expected: collection fails because `app.core.emotion` does not exist.

- [ ] **Step 3: Implement the minimal core types**

Implement:

```python
@dataclass(frozen=True, kw_only=True)
class EmotionState:
    emotion: str
    intensity: float

    def __post_init__(self) -> None:
        if self.emotion not in SUPPORTED_EMOTIONS:
            raise ValueError(f"Unsupported emotion: {self.emotion}")
        if not 0.0 <= self.intensity <= 1.0:
            raise ValueError(
                "Emotion intensity must be between 0.0 and 1.0"
            )
```

Define a runtime-checkable `EmotionDetector` Protocol with
`detect(message: str) -> EmotionState`, and export both types.

- [ ] **Step 4: Run the model tests and verify GREEN**

Run the Task 1 pytest command and expect all tests to pass.

### Task 2: Rule-Based and Mock Detectors

**Files:**
- Create: `backend/app/modules/emotion/rule_detector.py`
- Create: `backend/app/modules/emotion/mock_detector.py`
- Modify: `backend/app/modules/emotion/__init__.py`
- Create: `backend/tests/test_emotion_detectors.py`

- [ ] **Step 1: Write failing detector behavior tests**

Cover each emotion group, neutral output, intensity, earliest keyword
position, declaration-order tie behavior, configured mock output, and
configured mock exception propagation.

- [ ] **Step 2: Run detector tests and verify RED**

```powershell
uv run pytest tests/test_emotion_detectors.py -q --tb=short
```

Expected: imports fail because the detector implementations do not exist.

- [ ] **Step 3: Implement deterministic detectors**

Store rules in declaration order and choose the minimum
`(message.find(keyword), emotion_order, keyword_order)` among present
keywords. Return `neutral/0.0` when no candidate exists. Implement
`MockEmotionDetector(state, error=None)` with direct result or exception
behavior.

- [ ] **Step 4: Run detector tests and verify GREEN**

Run the Task 2 pytest command and expect all tests to pass.

### Task 3: Explicit Agent State and Context Propagation

**Files:**
- Modify: `backend/app/core/agent/state.py`
- Modify: `backend/app/core/agent/context.py`
- Modify: `backend/app/core/agent/controller.py`
- Modify: `backend/app/core/orchestrator/orchestrator.py`
- Modify: `backend/tests/test_agent_controller.py`
- Modify: `backend/tests/test_agent_context.py`
- Modify: `backend/tests/test_orchestrator_reasoning.py`

- [ ] **Step 1: Add failing propagation tests**

Assert old constructors default `emotion_state` to `None`; explicit state
survives AgentController construction; Orchestrator copies it to
AgentContext; and existing `emotion` remains the Companion state.

- [ ] **Step 2: Run focused tests and verify RED**

```powershell
uv run pytest tests/test_agent_controller.py tests/test_agent_context.py tests/test_orchestrator_reasoning.py -q --tb=short
```

Expected: failures for the missing `emotion_state` parameters and fields.

- [ ] **Step 3: Implement optional explicit propagation**

Add `emotion_state: EmotionState | None = None` to AgentState and
AgentContext. Add the optional keyword argument to `AgentController.run()`
and pass it into AgentState. Pass `state.emotion_state` into AgentContext in
Orchestrator. Do not change AgentLoop.

- [ ] **Step 4: Run focused tests and verify GREEN**

Run the Task 3 pytest command and expect all tests to pass.

### Task 4: Prompt Formatting

**Files:**
- Modify: `backend/app/core/agent/context_formatter.py`
- Modify: `backend/tests/test_context_formatter.py`

- [ ] **Step 1: Write failing prompt tests**

Assert a present user emotion renders:

```text
Current User Emotion:
Emotion: tired
Intensity: 1.0
```

Assert `None` omits the complete section and preserves existing output.
Assert Companion emotion and user emotion both appear without overwriting
each other.

- [ ] **Step 2: Run formatter tests and verify RED**

```powershell
uv run pytest tests/test_context_formatter.py -q --tb=short
```

Expected: the user emotion section is absent.

- [ ] **Step 3: Add the conditional formatter section**

Format only non-`None` `emotion_state`. Keep the existing Companion Emotion,
Memory, Conversation, Tasks, Tools, and current-message sections intact.

- [ ] **Step 4: Run formatter tests and verify GREEN**

Run the Task 4 pytest command and expect all tests to pass.

### Task 5: ChatService Detection and Failure Degradation

**Files:**
- Modify: `backend/app/modules/conversation/chat.py`
- Modify: `backend/tests/test_chat_service.py`

- [ ] **Step 1: Write failing ChatService tests**

Use recording detectors and controllers to verify detection occurs after user
message persistence and before Agent execution, detected state is passed to
the controller, a detector exception is logged and passes `None`, and Memory
extraction behavior remains unchanged.

- [ ] **Step 2: Run ChatService tests and verify RED**

```powershell
uv run pytest tests/test_chat_service.py -q --tb=short
```

Expected: constructor rejects `emotion_detector` or the controller call lacks
`emotion_state`.

- [ ] **Step 3: Implement optional detection**

Add `emotion_detector: EmotionDetector | None = None`. Detect after saving
the user message, catch detector exceptions with `logger.exception()`, and
pass the resulting state or `None` to AgentController. Do not persist it.

- [ ] **Step 4: Run ChatService tests and verify GREEN**

Run the Task 5 pytest command and expect all tests to pass.

### Task 6: Production Chat Assembly

**Files:**
- Modify: `backend/app/core/runtime/builder.py`
- Modify: `backend/tests/test_runtime_conversation.py`

- [ ] **Step 1: Write a failing builder test**

Build ChatService and assert its detector is one
`RuleBasedEmotionDetector`. Keep assertions that the existing AgentController,
MemoryService, ConversationService, and CompanionService instances are
reused.

- [ ] **Step 2: Run builder tests and verify RED**

```powershell
uv run pytest tests/test_runtime_conversation.py -q --tb=short
```

Expected: ChatService has no configured emotion detector.

- [ ] **Step 3: Inject the production detector**

Construct `RuleBasedEmotionDetector()` only in `build_chat_service()` and pass
it into ChatService. Do not modify `build_runtime()`.

- [ ] **Step 4: Run builder tests and verify GREEN**

Run the Task 6 pytest command and expect all tests to pass.

### Task 7: Full Chat Chain and Regression Verification

**Files:**
- Modify: `backend/tests/test_chat_agent_brain_integration.py`

- [ ] **Step 1: Extend the integration test**

Use two messages in one conversation. Make the second contain a supported
emotion keyword and assert the second GLM prompt contains:

- persisted User Memory
- first-turn User and Assistant conversation history
- existing Companion emotion
- `Current User Emotion`
- the second message exactly once outside recent history

- [ ] **Step 2: Run the integration test and verify RED**

```powershell
uv run pytest tests/test_chat_agent_brain_integration.py -q --tb=short
```

Expected: prompt lacks `Current User Emotion`.

- [ ] **Step 3: Complete any minimal integration wiring**

Only adjust request-local wiring required by the failing full-chain test. Do
not add persistence, ContextVar state, or changes to build_runtime.

- [ ] **Step 4: Run all backend tests**

```powershell
uv run pytest -q --tb=short
```

Expected: all tests pass except the existing optional real-GLM test may skip
when `GLM_API_KEY` is absent.

- [ ] **Step 5: Run frontend regression**

```powershell
npm test -- --run
npm run build
```

Run from `frontend`. Expected: all component tests pass and Vite production
build exits successfully. No frontend production code should change.

- [ ] **Step 6: Review architecture boundaries**

Confirm no changes to AgentLoop, build_runtime, MemoryStore,
ConversationStore, SQLite schemas, or frontend code, and confirm no emotion
data is persisted.
