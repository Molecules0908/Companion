# v0.29 LLM Brain Integration Foundation Design

## Goal

Introduce a clean, replaceable LLM foundation based on immutable response
snapshots, an asynchronous Provider Protocol, a narrow coordinating service,
and a deterministic mock provider. Keep the existing Agent and Runtime LLM
chain unchanged.

## Compatibility Strategy

The repository already contains a production-facing legacy contract:

```text
app/core/contracts/llm.py
    async generate(prompt) -> str

app/plugins/llm/
    MockLLM
    DeepSeekLLM
    mutable LLMResponse(content)

app/core/factory/llm_factory.py
    creates legacy providers
```

v0.29 adds an independent foundation:

```text
app/core/llm/
    immutable LLMResponse
    LLMProvider Protocol

app/modules/llm/
    LLMService
    MockLLMProvider
```

Both contracts coexist. This stage does not migrate, re-export, wrap, or
modify the legacy contract, providers, or factory. A future `LLMAdapter` may
bridge the two APIs after the Agent/Runtime migration is designed separately.

## Core Response Model

Create `app/core/llm/models.py`:

```python
@dataclass(frozen=True, kw_only=True)
class LLMResponse:
    content: str
    provider: str
    model: str | None = None
    response_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
```

Properties:

- `response_id` is a UUID4 string by default.
- `created_at` is UTC-aware by default.
- The dataclass is frozen and keyword-only.
- `content`, `provider`, and `model` are preserved exactly.
- No token counts, finish reasons, tool calls, streaming chunks, or raw
  provider payloads are introduced.

## Provider Protocol

Create `app/core/llm/provider.py`:

```python
@runtime_checkable
class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> LLMResponse:
        ...
```

The Protocol is asynchronous to support future remote APIs and local inference
services. It does not depend on Agent, Runtime, Memory, Conversation,
Companion, HTTP clients, or concrete model SDKs.

## LLM Service

Create `app/modules/llm/service.py`:

```python
class LLMService:
    def __init__(self, provider: LLMProvider):
        self.provider = provider

    async def generate(self, prompt: str) -> LLMResponse:
        return await self.provider.generate(prompt)
```

The service only delegates `prompt` to the provider and returns the resulting
snapshot. It performs no prompt validation, prompt templating, exception
translation, retry, memory lookup, personality injection, conversation
management, or Agent orchestration.

Provider exceptions propagate unchanged.

## Mock Provider

Create `app/modules/llm/mock_provider.py`:

```python
MockLLMProvider(
    content: str = "mock response",
    provider: str = "mock",
    model: str | None = None,
)
```

`generate(prompt)`:

1. Stores the exact prompt in `last_prompt`.
2. Returns a new `LLMResponse`.
3. Uses the configured `content`, `provider`, and `model`.
4. Generates a new UUID4 `response_id` and UTC-aware `created_at` on every
   call.

The mock does not parse, normalize, truncate, clean, template, or interpret
the prompt. Equal configuration and prompt values produce equal business
fields, while snapshot identity and timestamp are newly generated.

`last_prompt` begins as `None`. It exists only as deterministic observable
state for Provider/Service unit tests and is not a conversation history.

## Public Exports

Create focused package exports:

```text
app/core/llm/__init__.py
    LLMProvider
    LLMResponse

app/modules/llm/__init__.py
    LLMService
    MockLLMProvider
```

These exports do not replace any existing `app.core.contracts.llm` or
`app.plugins.llm` import.

## Test Strategy

TDD coverage will include:

### LLMResponse

- UUID4 default identifier.
- UTC-aware default timestamp.
- Frozen assignment rejection.
- Keyword-only construction.
- Exact preservation of `content`, `provider`, and optional `model`.
- Independent IDs across instances.

### LLMProvider and MockLLMProvider

- Structural Protocol conformance.
- Default configuration.
- Custom configuration.
- Prompt stored without modification.
- New response snapshot per call.
- Stable business fields across equivalent calls.

### LLMService

- Exact prompt delegation.
- Exact response object propagation.
- Provider exception identity preserved.
- No prompt validation, including empty-string pass-through.

### Compatibility and Regression

- Existing `MockLLM`, `DeepSeekLLM`, and `LLMFactory` tests remain unchanged
  and pass.
- Full `uv run pytest` regression passes.
- Diff and dependency inspection confirm no v0.29 edits to AgentLoop,
  AgentController, Runtime, Memory, Conversation, Companion, the legacy LLM
  contract, legacy plugins, or LLMFactory.

## Explicit Non-Goals

This stage does not implement or migrate:

- OpenAI, DeepSeek, or Qwen providers.
- A legacy-to-new adapter.
- Streaming or token callbacks.
- Function calling or tool binding.
- RAG or embeddings.
- Retry or fallback routing.
- Prompt templates.
- Agent/Runtime wiring.

