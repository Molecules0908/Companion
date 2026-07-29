# v0.39 Avatar State / Embodied Companion Foundation Design

## Goal

Define a platform-neutral Avatar output protocol that can later drive the web
avatar, Live2D, Unity, or a hardware robot. This version implements state
selection and Chat delivery only; it does not implement rendering engines,
animation, or robot control.

## AvatarState

`AvatarState` is a frozen, keyword-only dataclass with exactly:

- `status`
- `expression`
- `action`

Allowed status values:

- `idle`
- `listening`
- `thinking`
- `speaking`
- `sleeping`

Allowed expression values:

- `neutral`
- `happy`
- `sad`
- `concerned`
- `excited`

Allowed action values:

- `none`
- `wave`
- `blink`
- `nod`
- `shake`

Unsupported values raise `ValueError`. `AvatarState.default()` returns a new
`idle/neutral/none` snapshot.

## Controller Contract and Implementations

Core defines:

```python
class AvatarController(Protocol):
    def decide(
        self,
        context: AgentContext,
    ) -> AvatarState:
        ...
```

`RuleBasedAvatarController` reads only the request-scoped user
`AgentContext.emotion_state`:

- happy -> `idle/happy/wave`
- tired or anxious -> `idle/concerned/nod`
- all other values or no user emotion -> `idle/neutral/none`

All rule outputs use status `idle`. Listening, thinking, and speaking are
lifecycle states and are not inferred after Agent reasoning.

`MockAvatarController` returns a configured state or propagates a configured
exception and records received AgentContext values.

## Request-Scoped Output Bridge

The complete AgentContext exists only inside ConversationOrchestrator, while
ChatResult is assembled by ChatService. A request-local ContextVar bridges
the output without changing AgentContext or the AgentController return type.

`AvatarExecutionContext` is a frozen, keyword-only dataclass containing only:

- `avatar_state: AvatarState`

The API provides bind, get, update, and token-reset functions.

```text
ChatService
    -> bind AvatarExecutionContext(default state)
    -> AgentController.run()
    -> Orchestrator builds full AgentContext
    -> Agent decision completes
    -> AvatarController.decide(context)
    -> update current AvatarExecutionContext
    -> Agent returns text
    -> ChatService reads AvatarState
    -> reset outer ContextVar token in finally
    -> ChatResult
```

If no execution context is bound, Orchestrator may still call the Controller;
the selected output has no request consumer and is not stored globally.

ContextVar state is reset on success, exception, and cancellation. It contains
no Service, Runtime, AgentState, history, or persistent state.

## Orchestrator Semantics

ConversationOrchestrator accepts:

```python
avatar_controller: AvatarController | None = None
```

It calls the Controller with the complete AgentContext after AgentDecision
generation and before returning the decision. Controller errors propagate
unchanged.

If no Controller is configured, no Avatar update occurs; ChatService's bound
default remains `idle/neutral/none`.

## Chat and API Contract

ChatResult adds:

```python
avatar_state: AvatarState = field(
    default_factory=AvatarState.default
)
```

Existing `ChatResult(reply=..., conversation_id=...)` construction remains
valid.

ChatService binds the default AvatarExecutionContext immediately before the
Agent call, reads the final state after a successful Agent call, and always
resets the token. It does not call AvatarController directly or cache output.

`POST /chat` returns:

```json
{
  "reply": "...",
  "conversation_id": "...",
  "avatar_state": {
    "status": "idle",
    "expression": "happy",
    "action": "wave"
  }
}
```

The field is additive for existing JSON clients.

## Production Assembly

`build_runtime()` creates one `RuleBasedAvatarController` and injects it into
ConversationOrchestrator. Runtime, Container, AgentLoop, and AgentController
types remain unchanged.

## Frontend Contract

The Chat API client maps `avatar_state` to `avatarState`.

ChatPanel uses two distinct state sources:

- while the HTTP request is pending, it emits local lifecycle state
  `thinking`
- after success, it emits the backend AvatarState
- after failure, it emits `idle/neutral/none`

CompanionAvatar accepts both:

- legacy string, such as `"idle"`
- AvatarState object with status, expression, and action

It normalizes both forms and exposes:

- `data-avatar-status`
- `data-avatar-expression`
- `data-avatar-action`

Only the existing idle image is used. Every unsupported or unavailable image
state falls back to idle.

## Persistence and Architecture Boundaries

Avatar state is output only. It is not written to Memory, Conversation,
Knowledge, SQLite, or user profiles. There is no global or Service-member
last-state cache.

This version does not modify AgentContext or AgentController's `run() -> str`
contract.

## Testing Strategy

TDD coverage includes:

- AvatarState values, validation, frozen behavior, and default factory
- AvatarController Protocol and both implementations
- emotion mappings and fixed idle status
- ContextVar default, bind/update/reset, nested restoration, and async
  isolation
- Controller receiving the complete AgentContext
- missing Controller default output
- Controller error propagation
- ChatResult compatibility and API JSON
- Builder production controller assembly
- concurrent Chat requests not leaking states
- frontend API mapping, success/failure lifecycle, legacy/object Avatar input,
  data attributes, and image fallback
- complete backend and frontend regression

## Non-Goals

This version does not implement:

- Live2D
- Unity integration
- ROS
- hardware robot commands
- new image assets
- animation systems
- streaming lifecycle synchronization
