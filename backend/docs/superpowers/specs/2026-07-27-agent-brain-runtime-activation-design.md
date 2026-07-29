# v0.33 Agent Brain Runtime Activation Design

## Goal

Activate the v0.30 AgentBrain and v0.31 GLMProvider in the production Runtime
assembly so `/chat` can use the new Companion reasoning chain when a GLM API
key is configured.

## Runtime Object Graph

When `GLM_API_KEY` is non-empty:

```text
Chat API
    ↓
ChatService
    ↓
shared AgentController
    ↓
AgentLoop
    ↓
ConversationOrchestrator
    ↓
AgentBrain
    ↓
LLMService
    ↓
GLMProvider
    ↓
HTTPClient
```

The existing legacy LLM is still built and passed to Orchestrator because:

- `ConversationOrchestrator.handle()` remains on the legacy path.
- It is the assembly-time fallback when AgentBrain is absent.
- No approved migration removes the legacy contract yet.

## Assembly-Time Fallback

Builder reads `settings.glm_api_key`.

### Configured key

If the value is not the empty string:

```python
glm_provider = GLMProvider(
    api_key=settings.glm_api_key,
    model=settings.glm_model,
    client=http_client,
    timeout=settings.timeout,
)
llm_service = LLMService(glm_provider)
agent_brain = AgentBrain(llm_service)
```

The Brain is injected into ConversationOrchestrator.

### Empty key

If the value is exactly `""`, Builder does not create GLMProvider,
LLMService, or AgentBrain. Orchestrator receives `agent_brain=None` and
continues its existing legacy reasoning branch.

Whitespace is not silently normalized. Configuration values are passed
according to their explicit value; only the approved empty string means
"unconfigured."

## Runtime Failure Semantics

Once GLM is enabled, its errors propagate unchanged:

- HTTP failures
- authentication failures
- network errors
- invalid JSON
- malformed response structure

There is no request-time fallback to the legacy LLM, retry, error masking, or
fabricated assistant response. This preserves v0.31's transparent Provider
semantics.

## Builder Injection

Extend Builder compatibly:

```python
def build_runtime(
    settings: Settings | None = None,
    http_client: HTTPClient | None = None,
) -> CompanionRuntime:
    settings = settings or get_settings()
    http_client = http_client or HTTPClient()
```

Existing `build_runtime()` callers are unchanged. Tests can inject an explicit
Settings snapshot and recording/failing fake HTTP client without monkeypatching
global classes.

This is production dependency injection, not a test-only interface.

## Container

Container explicitly supplies its Settings snapshot:

```python
@lru_cache
def get_runtime() -> CompanionRuntime:
    return build_runtime(settings=get_settings())
```

The cache continues to provide one Runtime, AgentController, AgentLoop, and
ToolProvider.

`get_chat_service()` continues to reuse
`runtime.agent_controller`; it does not create another Agent stack.

## Prompt Context

ChatService binds the current immutable CompanionProfile before calling
AgentController. Orchestrator continues collecting memories and current
conversation fields before delegating to AgentBrain.

The GLM prompt must therefore include:

- Companion name
- personality
- speaking style
- relevant memory
- current user message
- current `conversation_id`
- tool definitions
- tool observations, when present
- tasks, when present

Conversation history is still not loaded; v0.30 defines Conversation Context
as the current message plus conversation ID.

## End-to-End API Test

The API integration test uses:

1. Explicit temporary Task, Memory, Conversation, and Companion database
   paths.
2. An explicit Settings object with a fake non-empty GLM key.
3. A recording fake HTTP client injected into `build_runtime`.
4. A MemoryItem pre-populated for the demo user.
5. `build_chat_service()` with the Runtime's existing AgentController.
6. FastAPI dependency override for that assembled ChatService.
7. `POST /chat`.

This exercises:

```text
HTTP route
→ ChatService
→ Runtime-owned AgentController
→ AgentLoop
→ Orchestrator
→ AgentBrain
→ LLMService
→ GLMProvider
→ fake HTTP client
```

It verifies the response and inspects the outgoing GLM prompt for Personality,
Memory, current message, and conversation ID.

Container singleton behavior is tested separately with `get_runtime()` and
`get_chat_service()`, confirming the ChatService controller is the same
Runtime controller.

## Test Strategy

### Builder

- Explicit Settings and fake HTTP client are retained in the new GLM chain.
- Non-empty key produces AgentBrain, LLMService, and GLMProvider.
- Model and timeout values are passed exactly.
- Empty key produces `agent_brain=None`.
- Existing legacy LLM remains present in both cases.

### Fallback and Errors

- Empty-key Runtime produces the existing mock legacy response.
- Enabled Brain does not call the legacy LLM.
- Fake GLM HTTP exception propagates unchanged through AgentController.

### Container

- `get_runtime()` remains cached.
- `get_chat_service()` shares the Runtime AgentController.
- Configured environment produces an AgentBrain in the cached Runtime.

### POST /chat

- Full new chain reaches the recording fake HTTP client.
- Assistant reply is returned and persisted normally.
- Prompt includes current CompanionProfile, relevant Memory, message, and
  conversation ID.
- Legacy LLM is not called.

### Regression

- Existing Runtime, Container, Chat, Orchestrator, Agent, and LLM tests pass.
- Full `uv run pytest` passes.

## Modified Production Scope

Only these production files change:

- `app/core/runtime/builder.py`
- `app/core/container.py`

No changes are made to Runtime class structure, AgentBrain, AgentLoop,
AgentController, ChatService, Frontend, Conversation, Memory, Companion,
LLMService, GLMProvider, or either LLMProvider contract.

## Explicit Non-Goals

This stage does not implement request-time model fallback, retry, model
routing, legacy/new adapters, streaming, function calling, conversation
history windows, or frontend changes.

