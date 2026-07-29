# v0.38 Knowledge / RAG Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deterministic document chunking and keyword retrieval and expose retrieved KnowledgeChunks to Agent prompts through the Orchestrator.

**Architecture:** Core owns immutable models and Chunker/Retriever Protocols. Module implementations perform fixed-character chunking and stable keyword scoring. Orchestrator optionally retrieves knowledge into AgentContext, while Prompt formatting is the only consumer representation.

**Tech Stack:** Python 3.12, frozen dataclasses, typing Protocol, pytest

---

### Task 1: Knowledge Models and Protocols

**Files:**
- Create: `backend/app/core/knowledge/__init__.py`
- Create: `backend/app/core/knowledge/models.py`
- Create: `backend/app/core/knowledge/chunker.py`
- Create: `backend/app/core/knowledge/retriever.py`
- Create: `backend/tests/test_knowledge_models.py`

- [ ] **Step 1: Write failing tests**

Cover UUID4 defaults, frozen assignment, keyword-only construction, exact
dataclass field names, and runtime Protocol conformance.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_knowledge_models.py -q --tb=short
```

Expected: `app.core.knowledge` cannot be imported.

- [ ] **Step 3: Implement minimal Core types**

Create the two frozen keyword-only dataclasses and runtime-checkable
KnowledgeChunker/KnowledgeRetriever Protocols. Export all four types.

- [ ] **Step 4: Verify GREEN**

Run the Task 1 command and expect all tests to pass.

### Task 2: SimpleChunker

**Files:**
- Create: `backend/app/modules/knowledge/__init__.py`
- Create: `backend/app/modules/knowledge/simple_chunker.py`
- Create: `backend/tests/test_simple_chunker.py`

- [ ] **Step 1: Write failing chunking tests**

Cover normal slices, overlap, short final slice, empty text, whitespace
preservation, source inheritance, independent IDs/lists, and every invalid
parameter boundary.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_simple_chunker.py -q --tb=short
```

Expected: SimpleChunker import fails.

- [ ] **Step 3: Implement fixed-character slicing**

Validate constructor parameters, calculate `step=chunk_size-overlap`, and
build KnowledgeChunks for `range(0, len(content), step)` until all content is
covered. Do not trim slices.

- [ ] **Step 4: Verify GREEN**

Run the Task 2 command and expect all tests to pass.

### Task 3: KeywordRetriever

**Files:**
- Create: `backend/app/modules/knowledge/keyword_retriever.py`
- Modify: `backend/app/modules/knowledge/__init__.py`
- Create: `backend/tests/test_keyword_retriever.py`

- [ ] **Step 1: Write failing retrieval tests**

Cover defensive copy, blank query, nonpositive limit, casefold matching,
whitespace terms, duplicate-term removal, occurrence scoring, zero filtering,
score order, stable tie order, source exclusion, and limit.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_keyword_retriever.py -q --tb=short
```

Expected: KeywordRetriever import fails.

- [ ] **Step 3: Implement deterministic scoring**

Build unique keywords using insertion-preserving dict semantics. Enumerate
chunks, calculate `sum(content.count(keyword) for keyword in keywords)`,
retain original indices, sort by negative score then index, and return the
limited Chunk list.

- [ ] **Step 4: Verify GREEN**

Run the Task 3 command and expect all tests to pass.

### Task 4: AgentContext and Prompt Formatting

**Files:**
- Modify: `backend/app/core/agent/context.py`
- Modify: `backend/app/core/agent/context_formatter.py`
- Modify: `backend/tests/test_agent_context.py`
- Modify: `backend/tests/test_context_formatter.py`

- [ ] **Step 1: Write failing context and Prompt tests**

Assert default empty compatibility, explicit Chunk preservation, complete
section omission when empty, exact Source/Content formatting, order
preservation, and coexistence with Memory, Conversation, Companion Emotion,
and User Emotion.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_agent_context.py tests/test_context_formatter.py -q --tb=short
```

Expected: AgentContext rejects `knowledge_context` and Prompt lacks the
section.

- [ ] **Step 3: Implement context field and conditional formatter**

Add the default-factory list and format each Chunk in input order. Place the
nonempty Relevant Knowledge section after conversation context and before
task/tool sections. Preserve every existing empty-context string.

- [ ] **Step 4: Verify GREEN**

Run the Task 4 command and expect all tests to pass.

### Task 5: Orchestrator Retrieval

**Files:**
- Modify: `backend/app/core/orchestrator/orchestrator.py`
- Modify: `backend/tests/test_orchestrator_reasoning.py`

- [ ] **Step 1: Write failing Orchestrator tests**

Cover no Retriever, exact current-message/limit call, result injection,
Retriever result order, and exact exception identity propagation.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_orchestrator_reasoning.py -q --tb=short
```

Expected: constructor rejects `knowledge_retriever`.

- [ ] **Step 3: Implement optional retrieval**

Add the optional Protocol dependency, call synchronously during `reason()`,
use empty list when absent, and pass results into AgentContext without
catching exceptions.

- [ ] **Step 4: Verify GREEN**

Run the Task 5 command and expect all tests to pass.

### Task 6: Regression and Boundary Verification

**Files:**
- Test only; no planned production changes

- [ ] **Step 1: Run Knowledge and Agent focused tests**

```powershell
uv run pytest tests/test_knowledge_models.py tests/test_simple_chunker.py tests/test_keyword_retriever.py tests/test_agent_context.py tests/test_context_formatter.py tests/test_orchestrator_reasoning.py -q --tb=short
```

- [ ] **Step 2: Run complete backend tests**

```powershell
uv run pytest -q --tb=short
```

Expected: all tests pass; optional real GLM test may skip without a key.

- [ ] **Step 3: Run frontend tests and build**

From `frontend`:

```powershell
npm test -- --run
npm run build
```

- [ ] **Step 4: Review boundaries**

Confirm no changes to AgentBrain, Builder, Runtime, Container, databases,
frontend production code, or persistence schemas. Confirm no embedding,
vector, PDF, OCR, reranking, or hidden sorting implementation.
