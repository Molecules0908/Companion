# v0.36 Emotion / Companion State Foundation Design

## Goal

Detect a small, explicit set of emotions in the current user message and
make that request-scoped observation available to Agent reasoning. User
emotion is not persisted and is not treated as a psychological assessment.

## State Semantics

Two distinct emotion concepts remain in the Agent context:

- `AgentContext.emotion` is the existing Companion-owned emotional state.
- `AgentContext.emotion_state` is the current user's emotion inferred from
  the current message.

The fields must coexist. The new user emotion must not overwrite or reuse the
existing Companion emotion field.

## Core Types

`app/core/emotion/models.py` defines a frozen, keyword-only
`EmotionState` snapshot:

```python
EmotionState(
    emotion: str,
    intensity: float,
)
```

Allowed emotions are:

- `happy`
- `sad`
- `tired`
- `angry`
- `anxious`
- `neutral`

Intensity must be between `0.0` and `1.0`, inclusive. An unsupported emotion
or an out-of-range intensity raises `ValueError`.

`app/core/emotion/detector.py` defines the `EmotionDetector` Protocol:

```python
def detect(message: str) -> EmotionState:
    ...
```

Core contains no rule implementation and has no dependency on Chat, Agent,
Runtime, Memory, or infrastructure.

## Detector Implementations

`RuleBasedEmotionDetector` is the production implementation. It performs
literal substring matching only:

- tired: `累`, `疲惫`, `困`, `压力大`
- sad: `难过`, `伤心`, `失落`
- happy: `开心`, `高兴`, `哈哈`
- angry: `生气`, `愤怒`
- anxious: `焦虑`, `紧张`, `担心`

A match returns intensity `1.0`. No match returns
`EmotionState(emotion="neutral", intensity=0.0)`.

If multiple keywords match, the keyword whose first occurrence is earliest in
the message wins. If positions are equal, declaration order decides:
`tired`, `sad`, `happy`, `angry`, `anxious`. This is deterministic and does
not estimate emotional degree or perform psychological inference.

`MockEmotionDetector` returns a configured `EmotionState` or raises a
configured exception. It exists only for consumer and failure-path tests.

## Request Data Flow

Emotion is passed explicitly through the existing request lifecycle:

```text
ChatService
    -> EmotionDetector.detect(message)
    -> AgentController.run(emotion_state=...)
    -> AgentState.emotion_state
    -> ConversationOrchestrator.reason()
    -> AgentContext.emotion_state
    -> Prompt Formatter
    -> AgentBrain / legacy LLM path
```

`AgentState.emotion_state`, `AgentContext.emotion_state`, and the
`AgentController.run()` parameter all default to `None` so existing callers
remain compatible. AgentLoop does not change.

ChatService accepts an optional `EmotionDetector`. `build_chat_service()`
injects one `RuleBasedEmotionDetector` into the production ChatService.
`build_runtime()` is not changed for this feature.

## Failure Semantics

ChatService detects emotion after persisting the user message and before
calling AgentController.

If detection raises:

- ChatService records the failure using `logger.exception()`.
- `emotion_state` becomes `None`.
- Agent execution continues.
- The exception is not returned to the user.

Existing Memory extraction and Companion context failure semantics remain
unchanged.

## Prompt Format

When `AgentContext.emotion_state` is present, the formatter adds:

```text
Current User Emotion:
Emotion: tired
Intensity: 1.0
```

When it is absent, this section is omitted completely and the prior prompt is
unchanged. The existing Companion emotion section remains separate.

Memory, recent conversation history, Companion emotion, and current user
emotion may all appear in the same prompt.

## Persistence and Security Boundary

User emotion is a derived observation for one request. It is never written to:

- MemoryStore
- ConversationStore
- SQLite
- a long-term user profile

No ContextVar or global state is used. Concurrent requests are isolated by
ordinary request-local objects and explicit parameter passing.

## Testing Strategy

TDD coverage includes:

- EmotionState immutability, allowed values, and intensity validation.
- Every rule group, neutral behavior, earliest-position precedence, and
  declaration-order tie breaking.
- Mock detector configured result and exception behavior.
- ChatService delegation, explicit AgentController argument, and detector
  failure degradation.
- AgentState and AgentContext compatibility and propagation.
- Prompt inclusion and omission.
- A complete `/chat` path in which Memory, Conversation history, Companion
  emotion, and current user emotion coexist.
- Full backend and frontend regression.

## Non-Goals

This version does not implement:

- emotion persistence
- medical or psychological judgment
- long-term emotion profiles
- degree inference
- LLM-based emotion detection
- embedding, vector search, or RAG
