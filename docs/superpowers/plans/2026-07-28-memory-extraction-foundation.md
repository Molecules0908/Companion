# v0.34.1 Memory Extraction Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist explicit profile, interest, and preference facts from user chat messages before Agent execution.

**Architecture:** ChatService coordinates an optional MemoryExtractor and the existing MemoryService. A deterministic rule extractor produces immutable candidates, while Builder injects it with the Runtime's existing MemoryService.

**Tech Stack:** Python 3.12, frozen dataclasses, Protocol, regex-free prefix rules, pytest, AnyIO, FastAPI TestClient

---

## File Structure

- Create `backend/app/core/memory/candidate.py`: immutable candidate validation.
- Create `backend/app/core/memory/extractor.py`: extraction protocol.
- Modify `backend/app/core/memory/__init__.py`: public Core exports.
- Create `backend/app/modules/memory/rule_extractor.py`: production explicit rules.
- Create `backend/app/modules/memory/mock_extractor.py`: deterministic test provider.
- Modify `backend/app/modules/conversation/chat.py`: extraction and persistence orchestration.
- Modify `backend/app/core/runtime/builder.py`: extend only `build_chat_service`.
- Modify `backend/app/core/container.py`: pass the existing Runtime MemoryService.
- Create `backend/tests/test_memory_candidate.py`.
- Create `backend/tests/test_memory_extractor.py`.
- Modify `backend/tests/test_chat_service.py`.
- Modify `backend/tests/test_runtime_conversation.py`.
- Modify `backend/tests/test_chat_agent_brain_integration.py`.

### Task 1: MemoryCandidate

- [ ] Write tests for keyword-only construction, frozen assignment failure,
  blank key/value errors, the three valid categories, and exact unsupported
  category failure.
- [ ] Run `uv run pytest tests/test_memory_candidate.py -q`; expect import
  failure because the model is absent.
- [ ] Implement `MemoryCandidate` as a frozen keyword-only dataclass and validate
  fields in `__post_init__`.
- [ ] Export it from `app.core.memory`.
- [ ] Re-run the model tests; expect all PASS.

### Task 2: Extractor contract and implementations

- [ ] Write tests proving `MemoryExtractor` structural compatibility,
  RuleBased extraction for both name prefixes, interest, both preference
  prefixes, whitespace/trailing punctuation, empty capture, unrelated messages,
  and new empty-list returns.
- [ ] Write Mock tests for exact call recording, fresh result lists, and
  configured exception propagation.
- [ ] Run `uv run pytest tests/test_memory_extractor.py -q`; expect import
  failures.
- [ ] Implement the Protocol, deterministic prefix table, punctuation trimming,
  and Mock.
- [ ] Re-run Extractor tests; expect all PASS.

### Task 3: ChatService Memory lifecycle

- [ ] Extend ChatService tests with recording Extractor and MemoryService fakes.
- [ ] Specify exact event order:

```text
save user -> extract -> save memory -> load companion
-> agent -> save assistant
```

- [ ] Specify exact system `user_id` and candidate field forwarding.
- [ ] Specify Extractor exception logging with continued Agent execution.
- [ ] Specify persistence exception identity propagation, retained user message,
  skipped Agent, skipped assistant, and retained earlier candidate saves.
- [ ] Run `uv run pytest tests/test_chat_service.py -q`; expect new tests to
  fail because dependencies are unsupported.
- [ ] Add optional constructor dependencies and one private extraction/persist
  helper. Catch only extraction exceptions; do not catch create-memory errors.
- [ ] Re-run ChatService tests; expect all old and new tests PASS.

### Task 4: Production assembly and closed-loop integration

- [ ] Add an assembly test asserting `build_chat_service` receives and retains
  the exact Runtime `memory.service`, and uses `RuleBasedMemoryExtractor`.
- [ ] Extend the GLM Fake integration to issue two `/chat` requests:
  `我叫黄郝辉。` followed by `我叫什么？`; assert persisted `name: 黄郝辉` and the
  second Prompt's `User Memory` section.
- [ ] Run
  `uv run pytest tests/test_runtime_conversation.py tests/test_chat_agent_brain_integration.py -q`;
  expect RED because production ChatService has no extractor.
- [ ] Add an optional final `memory_service` parameter to
  `build_chat_service`; create RuleBasedMemoryExtractor only when provided.
- [ ] Update Container to pass `runtime.orchestrator.memory.service`; do not
  create a Store or Service.
- [ ] Keep existing direct `build_chat_service` calls valid when the optional
  parameter is omitted.
- [ ] Re-run assembly and integration tests; expect PASS.

### Task 5: Verification

- [ ] Run `uv run pytest`.
- [ ] Confirm all backend tests pass and the optional live GLM test skips when
  no key is configured.
- [ ] Run `git diff --check` for touched files.
- [ ] Confirm `build_runtime`, Runtime, AgentLoop, AgentController,
  Orchestrator reasoning, LLMProvider, Vision, and Voice are unchanged.
- [ ] Report changed files, exact results, full Memory lifecycle, exception
  behavior, and architecture boundary checks.
