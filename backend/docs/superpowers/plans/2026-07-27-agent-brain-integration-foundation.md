# Agent Brain Integration Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an optional AgentBrain path that formats the existing AgentContext, calls the new LLMService, and parses LLMResponse content into AgentDecision while preserving the default legacy path.

**Architecture:** `app/modules/agent/brain.py` coordinates existing Core formatter/parser and module-layer LLMService. ConversationOrchestrator continues collecting context and delegates to AgentBrain only when explicitly injected.

**Tech Stack:** Python 3.12, async/await, frozen AgentContext, pytest, existing prompt formatter and decision parser.

---

## File Map

- Create `app/modules/agent/brain.py`: new reasoning coordinator.
- Create `app/modules/agent/__init__.py`: module export.
- Modify `app/core/orchestrator/orchestrator.py`: optional injection and branch.
- Create `tests/test_agent_brain.py`: Brain unit tests.
- Create `tests/test_orchestrator_agent_brain.py`: integration and fallback tests.
- Preserve AgentLoop, AgentController, Runtime, Builder, AgentContext,
  ConversationService, Memory, and Companion.

### Task 1: AgentBrain Unit

**Files:**
- Create: `tests/test_agent_brain.py`
- Create: `app/modules/agent/brain.py`
- Create: `app/modules/agent/__init__.py`

- [ ] **Step 1: Write failing Brain tests**

Construct an `AgentContext` containing CompanionProfile, memories, current
message, conversation ID, tools, observations, and tasks. Use a recording fake
new `LLMProvider` through real `LLMService`.

Assert:

- The fake receives a prompt containing every approved context value.
- Plain response content becomes `FinalAnswer`.
- Existing tool-call JSON becomes `ToolCall`.
- Provider exception object propagates unchanged.
- The frozen AgentContext and its field values are not replaced or mutated.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_agent_brain.py -q
```

Expected: import failure because `app.modules.agent.brain` does not exist.

- [ ] **Step 3: Implement minimal AgentBrain**

Implement:

```python
prompt = build_prompt_context(context)
response = await self.llm_service.generate(prompt)
return parse_agent_decision(response.content)
```

Do not add prompt sections or catch exceptions.

- [ ] **Step 4: Verify GREEN**

Run the same command. Expected: all Brain unit tests pass.

### Task 2: Orchestrator Optional Integration

**Files:**
- Create: `tests/test_orchestrator_agent_brain.py`
- Modify: `app/core/orchestrator/orchestrator.py`

- [ ] **Step 1: Write failing integration tests**

Test an Orchestrator with recording Memory, legacy LLM, tools, tasks,
CompanionExecutionContext, and AgentBrain backed by fake new Provider.

Assert:

- Normal AgentContext gathering still occurs.
- Fake new Provider prompt contains Personality, Memory, current conversation,
  tools, observations, and tasks.
- Result is the parsed `AgentDecision`.
- Legacy LLM is not called when Brain exists.
- A recording Brain receives the exact constructed AgentContext.
- Without Brain, legacy LLM path still runs.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_orchestrator_agent_brain.py -q
```

Expected: constructor rejects `agent_brain` or `reason()` does not delegate.

- [ ] **Step 3: Implement optional branch**

Add the final optional constructor parameter, save it, and branch immediately
after the existing AgentContext construction. Leave `handle()` and all context
collection unchanged.

- [ ] **Step 4: Verify GREEN**

Run:

```powershell
uv run pytest tests/test_agent_brain.py tests/test_orchestrator_agent_brain.py tests/test_orchestrator_reasoning.py -q
```

Expected: new and legacy reasoning tests pass.

### Task 3: Regression and Boundary Verification

**Files:**
- Review v0.30 diff only.

- [ ] **Step 1: Run related integration tests**

Run Agent, Orchestrator, Runtime, new/legacy LLM, and context formatter tests.
Expected: all pass.

- [ ] **Step 2: Check diff integrity and imports**

Run `git diff --check`, inspect status, and scan AgentBrain imports. Confirm no
v0.30 edits to AgentLoop, AgentController, Runtime, Builder, AgentContext,
ConversationService, Memory, or Companion.

- [ ] **Step 3: Run full suite**

```powershell
uv run pytest
```

Expected: all tests pass with only previously known third-party warnings.

- [ ] **Step 4: Report evidence**

Report changed files, exact test totals, new/legacy routing, prompt coverage,
exception behavior, and architecture boundary results.

