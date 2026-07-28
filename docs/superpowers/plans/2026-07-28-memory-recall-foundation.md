# v0.34.0 Memory Recall Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Load every persisted Memory for the current user into AgentBrain prompts without depending on keyword overlap.

**Architecture:** Extend the existing MemoryProvider abstraction with a backward-compatible `retrieve_all` method. The production adapter reads ordered `MemoryItem` snapshots from MemoryService, converts them into prompt strings, and Orchestrator places them in the existing `AgentContext.memories` field.

**Tech Stack:** Python 3.12, ABC contracts, immutable dataclasses, SQLite, pytest, AnyIO

---

## File Structure

- Modify `backend/app/core/contracts/memory.py`: add compatible full-user recall.
- Modify `backend/app/modules/memory/provider.py`: implement full recall and MemoryItem formatting.
- Modify `backend/app/modules/memory/sqlite_store.py`: add deterministic secondary ordering.
- Modify `backend/app/modules/memory/in_memory_store.py`: mirror SQLite ordering.
- Modify `backend/app/core/orchestrator/orchestrator.py`: use full recall in `reason()`.
- Modify `backend/app/core/agent/context_formatter.py`: render structured User Memory.
- Modify `backend/tests/test_memory_stores.py`: specify equal-time ordering.
- Modify `backend/tests/test_memory_provider.py`: specify full recall, formatting, isolation, and legacy behavior.
- Modify `backend/tests/test_context_formatter.py`: specify populated and empty Prompt behavior.
- Modify `backend/tests/test_orchestrator_reasoning.py`: specify full-recall delegation.
- Modify `backend/tests/test_agent_brain.py`: verify Memory reaches AgentBrain.
- Modify `backend/tests/test_chat_agent_brain_integration.py`: verify full runtime Prompt recall without keyword overlap.

### Task 1: Stable Memory ordering

- [ ] Add a parameterized Store test with equal `created_at` values and explicit
  memory IDs `memory-a` and `memory-b`; expect `memory-b` before `memory-a`.
- [ ] Run `uv run pytest tests/test_memory_stores.py -q` and verify the new test
  fails for the existing insertion-dependent ordering.
- [ ] Change SQLite ordering to
  `ORDER BY created_at DESC, memory_id DESC`.
- [ ] Change InMemory sorting to
  `key=lambda memory: (memory.created_at, memory.memory_id), reverse=True`.
- [ ] Re-run the Store test and verify it passes.

### Task 2: Full-user MemoryProvider recall

- [ ] Add Provider tests that create explicit `name`, `preference`, and
  cross-user memories and expect:

```python
await provider.retrieve_all("user-a") == [
    "preference: AI",
    "name: 黄郝辉",
]
```

- [ ] Add a compatibility-memory test expecting a Memory whose key equals its
  ID to render only its value.
- [ ] Keep a test proving `retrieve(user_id, query)` still performs keyword
  matching.
- [ ] Change the chat/GLM integration fixture to persist `name: 黄郝辉`, ask
  `我叫什么？`, and expect `User Memory:\n- name: 黄郝辉`.
- [ ] Run
  `uv run pytest tests/test_memory_provider.py tests/test_chat_agent_brain_integration.py -q`
  and verify RED because full recall and structured Prompt formatting are
  missing.
- [ ] Add a concrete compatibility method to `MemoryProvider`:

```python
async def retrieve_all(self, user_id: str) -> list[str]:
    return await self.retrieve(user_id=user_id, query="")
```

- [ ] Override it in `InMemoryMemoryProvider` using
  `self.service.list_memories(user_id)` and format explicit keys as
  `key: value`, while UUID compatibility keys produce value only.
- [ ] Re-run Provider tests and verify GREEN.

### Task 3: Orchestrator and Prompt integration

- [ ] Update Orchestrator fakes to record `retrieve_all` calls and add a test
  proving `reason()` asks only for the system `user_id`, not the current message.
- [ ] Add formatter tests expecting:

```text
User Memory:
- name: 黄郝辉
- preference: AI
```

- [ ] Add an empty-memory regression assertion that the Prompt retains
  `Memories:\n\n` and does not contain `User Memory:`.
- [ ] Run
  `uv run pytest tests/test_orchestrator_reasoning.py tests/test_context_formatter.py -q`
  and verify RED.
- [ ] Change only `ConversationOrchestrator.reason()` to call
  `await self.memory.retrieve_all(user_id=state.user_id)`.
- [ ] Format non-empty memories as bullet lines under `User Memory`; retain the
  old empty `Memories` section.
- [ ] Re-run both test files and verify GREEN.

### Task 4: AgentBrain and runtime integration

- [ ] Add an AgentBrain assertion that structured User Memory appears in the
  prompt passed to LLMService.
- [ ] Run
  `uv run pytest tests/test_agent_brain.py tests/test_chat_agent_brain_integration.py -q`
  and verify the AgentBrain and full runtime integration paths are GREEN.
- [ ] Confirm no compatibility adjustment modified AgentBrain, AgentLoop,
  AgentController, Runtime, or ChatService.

### Task 5: Complete verification

- [ ] Run `uv run pytest` from `backend/`.
- [ ] Confirm every backend test passes and the optional live GLM test remains
  skipped without a key.
- [ ] Run `git diff --check`.
- [ ] Confirm implementation changes are limited to the Memory contract,
  adapter, stores, Orchestrator reasoning, Prompt formatter, and related tests.
- [ ] Report exact changed files, test results, Memory Recall data flow, and
  architecture boundary results.
