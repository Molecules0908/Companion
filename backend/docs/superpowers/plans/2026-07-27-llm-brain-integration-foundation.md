# LLM Brain Integration Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an immutable LLM response model, asynchronous provider Protocol, deterministic mock provider, and narrow delegating service without changing the existing Agent/Runtime LLM chain.

**Architecture:** New contracts live under `app/core/llm`; provider implementations and orchestration live under `app/modules/llm`. Legacy `app/core/contracts/llm.py`, `app/plugins/llm`, and `LLMFactory` remain independent and unchanged.

**Tech Stack:** Python 3.12, frozen dataclasses, `typing.Protocol`, async/await, pytest, AnyIO.

---

## File Map

- Create `app/core/llm/models.py`: immutable `LLMResponse`.
- Create `app/core/llm/provider.py`: asynchronous runtime-checkable Protocol.
- Create `app/core/llm/__init__.py`: Core exports.
- Create `app/modules/llm/mock_provider.py`: deterministic test provider.
- Create `app/modules/llm/service.py`: provider delegation.
- Create `app/modules/llm/__init__.py`: module exports.
- Create `tests/test_llm_models.py`: response snapshot tests.
- Create `tests/test_llm_foundation.py`: provider and service tests.
- Preserve existing LLM tests and implementation files unchanged.

### Task 1: Immutable LLMResponse

**Files:**
- Create: `tests/test_llm_models.py`
- Create: `app/core/llm/models.py`
- Create: `app/core/llm/__init__.py`

- [ ] **Step 1: Write failing model tests**

Test:

```python
response = LLMResponse(content="reply", provider="mock", model="model-a")
```

Assert UUID4 `response_id`, UTC-aware `created_at`, exact field values,
keyword-only construction, frozen assignment failure, default `model is None`,
and independent response IDs.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_llm_models.py -q
```

Expected: import failure because `app.core.llm` does not exist.

- [ ] **Step 3: Implement the minimal model**

Use frozen, keyword-only `dataclass`, UUID4 string factory, and
`datetime.now(UTC)` factory. Do not add validation or metadata fields.

- [ ] **Step 4: Verify GREEN**

Run the same command. Expected: all model tests pass.

### Task 2: LLMProvider and MockLLMProvider

**Files:**
- Create: `tests/test_llm_foundation.py`
- Create: `app/core/llm/provider.py`
- Create: `app/modules/llm/mock_provider.py`
- Modify: `app/core/llm/__init__.py`
- Create: `app/modules/llm/__init__.py`

- [ ] **Step 1: Write failing provider/mock tests**

Use an async test to assert:

```python
provider = MockLLMProvider(
    content="configured",
    provider="test-provider",
    model="test-model",
)
response = await provider.generate(" exact prompt ")
```

Verify runtime Protocol conformance, exact `last_prompt`, configured response
fields, fresh UUIDs between calls, UTC timestamps, and default configuration.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_llm_foundation.py -q
```

Expected: missing provider/mock imports.

- [ ] **Step 3: Implement Protocol and mock**

Define a runtime-checkable async `LLMProvider` Protocol. Initialize
`last_prompt` to `None`; assign the prompt unchanged before returning a new
`LLMResponse`.

- [ ] **Step 4: Verify provider/mock tests**

Run selected tests with:

```powershell
uv run pytest tests/test_llm_foundation.py -k "protocol or mock" -q
```

Expected: selected tests pass.

### Task 3: LLMService Delegation

**Files:**
- Modify: `tests/test_llm_foundation.py`
- Create: `app/modules/llm/service.py`
- Modify: `app/modules/llm/__init__.py`

- [ ] **Step 1: Write failing service tests**

Use recording and failing providers to verify:

- Exact prompt pass-through, including an empty string.
- The exact provider response object is returned.
- Provider exceptions propagate by object identity.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_llm_foundation.py -q
```

Expected: service imports or delegation tests fail because the service is
missing.

- [ ] **Step 3: Implement minimal service**

Store the injected Protocol and implement:

```python
async def generate(self, prompt: str) -> LLMResponse:
    return await self.provider.generate(prompt)
```

- [ ] **Step 4: Verify GREEN**

Run:

```powershell
uv run pytest tests/test_llm_models.py tests/test_llm_foundation.py -q
```

Expected: all new foundation tests pass.

### Task 4: Compatibility and Full Regression

**Files:**
- Preserve `app/core/contracts/llm.py`.
- Preserve `app/plugins/llm/`.
- Preserve `app/core/factory/llm_factory.py`.
- Preserve AgentLoop, AgentController, Runtime, Memory, Conversation, and Companion.

- [ ] **Step 1: Run legacy and new LLM tests**

```powershell
uv run pytest tests/test_llm_models.py tests/test_llm_foundation.py tests/test_llm_factory.py tests/test_deepseek_provider.py -q
```

Expected: all pass.

- [ ] **Step 2: Check diff integrity and forbidden scope**

Run `git diff --check`, inspect `git status --short`, and scan new LLM imports
for Agent, Runtime, Memory, Conversation, Companion, legacy plugins, and
concrete network clients.

- [ ] **Step 3: Run full regression**

```powershell
uv run pytest
```

Expected: all tests pass; only previously known third-party warnings may
remain.

- [ ] **Step 4: Report evidence**

Report changed files, exact test totals, Provider/Service/Core design,
compatibility status, and architecture boundary results.

