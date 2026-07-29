# v0.40 Real Companion Loop Lifecycle Foundation

## Goal

Add a request-scoped, observable Companion interaction lifecycle without
changing the synchronous `/chat` response model or conflating execution
phases with Avatar expression and action intent.

The lifecycle is an internal execution trace in v0.40. It is not streamed to
the frontend and is not persisted.

## Domain Model

### AvatarLifecycleState

`AvatarLifecycleState` is a string enum with these values:

- `LISTENING`
- `THINKING`
- `SPEAKING`
- `IDLE`

The enum represents the current interaction phase. It does not represent
emotion, expression, or animation intent.

### AvatarLifecycleEvent

`AvatarLifecycleEvent` is a frozen, keyword-only dataclass:

```python
AvatarLifecycleEvent(
    state: AvatarLifecycleState,
    created_at: datetime,
)
```

`created_at` defaults to `datetime.now(UTC)` and must always be UTC-aware.
Constructing an event with a naive or non-UTC datetime raises `ValueError`.
The event has no UUID, user ID, or conversation ID because request ownership
is supplied by the lifecycle ContextVar.

### AvatarLifecycleContext

`AvatarLifecycleContext` is a frozen, keyword-only request snapshot:

```python
AvatarLifecycleContext(
    current_state: AvatarLifecycleState,
    events: tuple[AvatarLifecycleEvent, ...],
)
```

The ContextVar API provides bind, get, transition, and token reset operations.
Each transition creates an event and replaces the current context with a new
snapshot whose event tuple is the previous tuple plus the new event. Existing
contexts and tuples are never mutated.

The default unbound value is `None`. A transition without a bound context is
a no-op so lower layers do not create implicit request state.

## Lifecycle Ownership and Sequence

`ChatService` owns the lifecycle because it owns the complete request
boundary. Its successful sequence is:

```text
persist user message
bind AvatarLifecycleContext
LISTENING
run Emotion, Memory, and Companion pre-processing
THINKING
AgentController.run()
SPEAKING
persist assistant message
IDLE
construct ChatResult
reset lifecycle ContextVar
```

Binding occurs after the user message is saved. This preserves the established
rule that real user input is persisted first. The initial bound snapshot uses
`current_state=IDLE` and an empty event tuple; `LISTENING` is the first recorded
event.

`ChatResult` gains:

```python
lifecycle_events: tuple[AvatarLifecycleEvent, ...] = ()
```

The default preserves existing construction sites. `ChatService` captures the
final event tuple before token reset and returns it in `ChatResult`.

## Failure and Cancellation Semantics

Every path after lifecycle binding transitions to `IDLE` exactly once before
the original exception or cancellation propagates:

- Pre-processing failure records `LISTENING`, then `IDLE`.
- An Agent failure or cancellation records `LISTENING`, `THINKING`, then
  `IDLE`; it never records `SPEAKING`.
- An assistant-message persistence failure records `LISTENING`, `THINKING`,
  `SPEAKING`, then `IDLE`.

The ContextVar token is reset in `finally` on success, failure, and
cancellation. No error is swallowed or replaced. No assistant message is
fabricated.

## AvatarState Boundary

The v0.39 `AvatarState` remains the expression/action output contract.
`RuleBasedAvatarController` continues to return its existing idle status plus
the selected expression and action.

`AvatarLifecycleState` is a separate request phase protocol. Lifecycle values
must not be written into `AvatarState.status`, and lifecycle transitions do
not change the AvatarController rules.

## API and Frontend

`POST /chat` continues to return `reply`, `conversation_id`, and
`avatar_state`. It does not serialize `lifecycle_events`.

The frontend remains honest about transport capabilities:

- During a request, `ChatPanel` shows its local `thinking` state.
- On success, it applies the backend's final `AvatarState`.
- On failure, it restores the default AvatarState.
- `CompanionAvatar` normalizes lifecycle, expression, and action as separate
  presentation inputs, while retaining compatibility with the current string
  and structured AvatarState props.

No intermediate backend lifecycle is presented as real-time because the
current endpoint is request-response only.

## Concurrency and Storage Boundaries

The lifecycle uses `ContextVar` and token reset, providing isolation between
concurrent asyncio tasks. It uses no global mutable state or service-level
cache.

Lifecycle events are execution traces only. They are not written to Memory,
Conversation, Knowledge, SQLite, or any user profile.

## Testing

TDD coverage includes:

- enum string values;
- frozen and keyword-only event/context models;
- UTC-aware default timestamps and rejection of naive/non-UTC timestamps;
- bind, transition, immutable tuple snapshots, reset, and unbound behavior;
- asyncio concurrency isolation;
- successful lifecycle ordering;
- pre-processing, Agent, cancellation, and assistant-save failure ordering;
- `ChatResult` default compatibility;
- API exclusion of lifecycle events;
- frontend local-thinking/final-Avatar behavior and presentation
  normalization;
- complete backend and frontend regression suites and frontend production
  build.

## Non-goals

v0.40 does not implement:

- SSE;
- WebSocket;
- streaming responses;
- lifecycle persistence;
- Live2D;
- Unity;
- robot or hardware control.

The immutable event sequence is designed to be reusable as a future
SSE/WebSocket event source in v0.41.
