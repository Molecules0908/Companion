# Real GLM Provider Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a real GLM provider for the new asynchronous LLM Protocol, backed by explicit configuration and the existing HTTPClient.

**Architecture:** Settings owns environment loading. GLMProvider receives explicit API key/model/client/timeout values, converts one prompt into the official chat-completions request, and maps the response into immutable LLMResponse.

**Tech Stack:** Python 3.12, async/await, HTTPClient/httpx, pytest, environment variables.

---

## File Map

- Modify `app/core/config/settings.py`: GLM environment configuration.
- Create `app/modules/llm/glm_provider.py`: real Provider.
- Modify `app/modules/llm/__init__.py`: public export.
- Create `tests/test_glm_settings.py`: configuration tests.
- Create `tests/test_glm_provider.py`: recording fake HTTP tests.
- Create `tests/test_glm_provider_integration.py`: credential-gated live test.
- Preserve LLMService, LLMProvider, AgentBrain, AgentLoop, AgentController,
  Runtime, and Builder.

### Task 1: GLM Settings

**Files:**
- Create: `tests/test_glm_settings.py`
- Modify: `app/core/config/settings.py`

- [ ] **Step 1: Write failing settings tests**

Assert `Settings()` defaults and environment overrides:

```python
glm_api_key == ""
glm_model == "glm-4-flash"
```

Use monkeypatch with `GLM_API_KEY` and `GLM_MODEL`, then call `get_settings()`.

- [ ] **Step 2: Verify RED**

Run `uv run pytest tests/test_glm_settings.py -q`.
Expected: missing Settings attributes.

- [ ] **Step 3: Implement minimal configuration**

Add the two dataclass fields and `os.getenv` mappings without changing existing
settings.

- [ ] **Step 4: Verify GREEN**

Run the same test. Expected: all settings tests pass.

### Task 2: GLMProvider HTTP Contract

**Files:**
- Create: `tests/test_glm_provider.py`
- Create: `app/modules/llm/glm_provider.py`
- Modify: `app/modules/llm/__init__.py`

- [ ] **Step 1: Write failing request/response tests**

Create a recording fake client and verify:

- Runtime Protocol conformance.
- Exact URL and timeout.
- Bearer and content-type headers.
- Exact prompt and configured model in messages.
- Successful response mapping to GLM LLMResponse.
- Injection into unchanged LLMService.

- [ ] **Step 2: Verify RED**

Run `uv run pytest tests/test_glm_provider.py -q`.
Expected: GLMProvider import failure.

- [ ] **Step 3: Implement minimal Provider**

Define the official URL constant, explicit constructor, generate-time empty-key
guard, HTTP call, direct response indexing, and LLMResponse mapping.

- [ ] **Step 4: Verify successful-path GREEN**

Run provider tests selected with `-k "request or response or protocol or service"`.
Expected: selected tests pass.

### Task 3: GLMProvider Error Semantics

**Files:**
- Modify: `tests/test_glm_provider.py`
- Modify only if needed: `app/modules/llm/glm_provider.py`

- [ ] **Step 1: Add error tests**

Cover:

- Empty key exact RuntimeError and zero client calls.
- HTTP exception identity propagation.
- Client JSON-decoding `ValueError` identity propagation.
- Missing choices/message/content natural KeyError.
- Invalid response container natural TypeError.

- [ ] **Step 2: Verify behavior**

Run full `tests/test_glm_provider.py`. The direct implementation should satisfy
the tests without wrappers; if a failure identifies accidental catching or
conversion, remove that behavior.

### Task 4: Optional Live Integration

**Files:**
- Create: `tests/test_glm_provider_integration.py`

- [ ] **Step 1: Add credential-gated test**

Read `GLM_API_KEY` directly from `os.environ`. If empty, call
`pytest.skip("GLM_API_KEY is not configured")`. Read `GLM_MODEL` with the
approved default, use real HTTPClient, send a small prompt, and assert non-empty
GLM response fields.

- [ ] **Step 2: Run integration test**

Run `uv run pytest tests/test_glm_provider_integration.py -q`.
Expected without key: one skipped test. With key: one passing live request.

### Task 5: Regression and Boundaries

**Files:**
- Review v0.31 diff only.

- [ ] **Step 1: Run new and related LLM tests**

Run GLM settings/provider tests plus new LLM Foundation and AgentBrain tests.

- [ ] **Step 2: Verify diff and forbidden imports**

Run `git diff --check`; inspect status and GLM imports. Confirm no changes to
LLMService, LLMProvider, AgentBrain, AgentLoop, AgentController, Runtime, or
Builder.

- [ ] **Step 3: Run full regression**

Run `uv run pytest`. Expected: all ordinary tests pass and the live GLM test
skips when no credential exists.

- [ ] **Step 4: Report evidence**

Report changed files, passed/skipped totals, HTTP contract, configuration,
exception semantics, and architecture boundary results.

