# Agent Brain Runtime Activation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Activate AgentBrain with GLMProvider in the production Runtime assembly when a GLM API key is configured, retaining the legacy path when it is absent.

**Architecture:** Builder remains the composition root and conditionally creates GLMProvider → LLMService → AgentBrain from explicit Settings and HTTPClient dependencies. Container builds and caches one Runtime from one Settings snapshot.

**Tech Stack:** Python 3.12, pytest, FastAPI TestClient, existing Provider/Service/Agent abstractions.

---

## File Map

- Modify `app/core/runtime/builder.py`: explicit dependencies and conditional Brain.
- Modify `app/core/container.py`: explicit Settings passed to cached Builder.
- Modify `tests/conftest.py`: remove ambient GLM key by default for test isolation.
- Create `tests/test_runtime_agent_brain_activation.py`: Builder/fallback/errors.
- Create `tests/test_container_agent_brain_activation.py`: cached assembly.
- Create `tests/test_chat_agent_brain_integration.py`: full HTTP route chain.
- Do not modify Runtime class, AgentBrain, AgentController, ChatService,
  Frontend, Memory, Conversation, Companion, LLMService, or GLMProvider.

### Task 1: Builder Object Graph

**Files:**
- Create `tests/test_runtime_agent_brain_activation.py`
- Modify `tests/conftest.py`
- Modify `app/core/runtime/builder.py`

- [ ] Write failing tests for `build_runtime(settings=..., http_client=...)`.
- [ ] Verify RED from unsupported Builder parameters or missing Brain.
- [ ] Add compatible optional parameters and retain default construction.
- [ ] Conditionally create GLMProvider, LLMService, and AgentBrain only for a
  non-empty key.
- [ ] Inject optional Brain into Orchestrator.
- [ ] Verify configured object identity/model/timeout and empty-key `None`.
- [ ] Verify enabled GLM errors propagate and the legacy LLM is not called.

### Task 2: Container Assembly

**Files:**
- Create `tests/test_container_agent_brain_activation.py`
- Modify `app/core/container.py`

- [ ] Write failing test that sets GLM environment, clears caches, and expects
  one cached Runtime containing AgentBrain.
- [ ] Verify RED before Container passes explicit Settings.
- [ ] Change `get_runtime()` to `build_runtime(settings=get_settings())`.
- [ ] Verify Runtime and ChatService caches reuse the same AgentController.
- [ ] Clear caches in test cleanup.

### Task 3: POST /chat Full Chain

**Files:**
- Create `tests/test_chat_agent_brain_integration.py`

- [ ] Pre-populate a temporary Memory SQLite database for `demo-user`.
- [ ] Build Runtime with explicit Settings and recording fake HTTP client.
- [ ] Build ChatService around the Runtime-owned AgentController.
- [ ] Override FastAPI's ChatService dependency and POST `/chat`.
- [ ] Verify returned GLM reply and one fake HTTP request.
- [ ] Verify prompt includes default Companion name/personality/style, relevant
  memory, current message, and generated conversation ID.
- [ ] Verify user and assistant messages persist.

### Task 4: Regression and Boundaries

- [ ] Run new activation tests and existing Runtime/Container/Chat/Agent/LLM
  tests.
- [ ] Run `git diff --check`.
- [ ] Inspect imports and changed files for the approved production scope.
- [ ] Run complete `uv run pytest`.
- [ ] Report exact tests, object graph, fallback, prompt evidence, and boundary
  results.

