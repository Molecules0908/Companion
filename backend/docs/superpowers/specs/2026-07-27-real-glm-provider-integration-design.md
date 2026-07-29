# v0.31 Real GLM Provider Integration Design

## Goal

Add a real, replaceable GLM implementation of the v0.29 asynchronous
`LLMProvider` Protocol. Configure it through environment-backed Settings,
verify its HTTP contract using a fake client, and provide an opt-in live API
test that skips when no key is available.

## Official API Contract

GLM uses the synchronous chat-completions endpoint:

```text
POST https://open.bigmodel.cn/api/paas/v4/chat/completions
```

Authentication:

```text
Authorization: Bearer <GLM_API_KEY>
Content-Type: application/json
```

Minimal request body:

```json
{
  "model": "<configured GLM_MODEL>",
  "messages": [
    {
      "role": "user",
      "content": "<prompt>"
    }
  ]
}
```

The Provider reads response content from:

```python
response["choices"][0]["message"]["content"]
```

Official reference:
`https://docs.bigmodel.cn/api-reference/模型-api/对话补全`

## Configuration

Extend `Settings` with:

```python
glm_api_key: str = ""
glm_model: str = "glm-4-flash"
```

`get_settings()` reads:

```text
GLM_API_KEY
GLM_MODEL
```

Defaults:

```text
GLM_API_KEY=""
GLM_MODEL="glm-4-flash"
```

No base URL setting is introduced in v0.31; the approved official endpoint is
a Provider constant. Existing LLM and DeepSeek settings remain unchanged.

## GLMProvider

Create `app/modules/llm/glm_provider.py`.

Constructor:

```python
GLMProvider(
    api_key: str,
    model: str,
    client: HTTPClient,
    timeout: int = 30,
)
```

The Provider receives explicit configuration and does not depend on Settings,
Runtime, Container, Builder, AgentBrain, or LLMService.

It structurally implements the current new Protocol:

```python
async def generate(self, prompt: str) -> LLMResponse
```

Execution:

1. If `api_key == ""`, raise:

   ```text
   RuntimeError("GLM_API_KEY is not configured")
   ```

2. Call the injected HTTP client with the official URL, Bearer authorization,
   JSON content type, configured model, exact prompt, and configured timeout.
3. Parse `choices[0].message.content`.
4. Return:

   ```python
   LLMResponse(
       content=content,
       provider="glm",
       model=self.model,
   )
   ```

`LLMResponse` generates its own UUID4 and UTC timestamp.

The prompt is not cleaned, templated, truncated, or otherwise changed.

## HTTP Abstraction

The existing `HTTPClient.post()` already provides the required asynchronous
JSON POST interface. GLMProvider uses that injected client without modifying
it.

Unit tests use a recording fake client with the same call shape. No network
request is made in ordinary test execution.

## Error Semantics

- Construction does not validate the API key.
- An empty key fails only when `generate()` is called.
- HTTP client exceptions propagate by object identity.
- Missing `choices`, `message`, or `content` propagates the natural
  `KeyError`.
- Invalid container types propagate the natural `TypeError`.
- No fallback response, retry, error wrapper, or recovery is added.

## Public Exports

Export `GLMProvider` from `app/modules/llm/__init__.py` alongside
`LLMService` and `MockLLMProvider`.

The current `LLMProvider` Protocol and `LLMService` are unchanged.

## Test Strategy

### Settings Tests

- `Settings()` defaults to `glm_api_key=""`.
- `Settings()` defaults to `glm_model="glm-4-flash"`.
- `get_settings()` reads `GLM_API_KEY` and `GLM_MODEL`.
- Existing DeepSeek and common timeout configuration remains unchanged.

### Mock HTTP Provider Tests

- GLMProvider structurally implements the new Protocol.
- Correct URL.
- Correct `Authorization: Bearer ...` and content-type headers.
- Correct model, exact prompt, messages shape, and timeout.
- Successful response becomes an immutable `LLMResponse`.
- Response provider is `"glm"` and model is the configured model.
- Empty key raises the exact RuntimeError before the client is called.
- HTTP exception object propagates unchanged.
- Missing `choices`, `message`, or `content` raises `KeyError`.
- Invalid response container shapes raise `TypeError`.

### LLMService Compatibility

- A real GLMProvider instance can be injected into unchanged `LLMService`.
- The Service returns the Provider's `LLMResponse`.

### Optional Live Test

Create a separately marked live test which:

- Reads `GLM_API_KEY` from the process environment.
- Calls `pytest.skip` when it is empty or absent.
- Reads `GLM_MODEL`, defaulting to `"glm-4-flash"`.
- Uses the real HTTPClient.
- Sends a small deterministic prompt.
- Asserts non-empty content, provider `"glm"`, and configured model.

The normal suite is safe without credentials. The test makes no request when
the key is missing.

## Assembly and Compatibility Boundary

Builder is not modified. Runtime remains on its current legacy LLM assembly.
v0.31 supplies a real provider implementation for future new-chain assembly,
but does not introduce the legacy/new Adapter.

No v0.31 changes are made to:

- AgentBrain
- AgentLoop
- AgentController
- Runtime
- Builder
- LLMService
- the new LLMProvider Protocol
- legacy DeepSeekLLM, MockLLM, or LLMFactory

## Explicit Non-Goals

This stage does not implement streaming, native function calling, tool
calling, retries, fallback models, message-history refactoring, SDK
integration, AgentBrain assembly, or Runtime migration.

