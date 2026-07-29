# v0.34.0 Memory Recall Foundation Design

## Goal

Make every persisted memory for the current user available to AgentBrain before
it generates a response. Memory recall must not depend on keyword overlap
between the saved fact and the current user message.

This stage assumes the Memory already exists. It does not extract or save
Memory automatically from conversation text.

## Existing Architecture and Root Cause

The workspace already has:

- immutable `MemoryItem` snapshots;
- a `MemoryStore` protocol;
- independent SQLite and in-memory stores;
- `MemoryService` CRUD and compatibility `remember`/`recall` methods;
- a `MemoryProvider` abstraction;
- `AgentContext.memories: list[str]`;
- Prompt formatting and AgentBrain integration.

`ConversationOrchestrator.reason()` currently calls:

```text
MemoryProvider.retrieve(user_id, current_message)
```

The production provider delegates to `MemoryService.recall`, which performs a
case-insensitive substring match against the Memory key and value. A saved fact
such as `我叫黄郝辉` therefore does not match a later question such as
`我叫什么？`. The resulting AgentContext contains no Memory even though the
fact is persisted correctly.

## Dependency Design

The dependency direction remains:

```text
ConversationOrchestrator
    -> MemoryProvider
        -> MemoryService
            -> MemoryStore
```

The Orchestrator must not depend directly on `MemoryService`,
`SQLiteMemoryStore`, or database details.

`MemoryProvider` gains:

```python
async def retrieve_all(
    self,
    user_id: str,
) -> list[str]
```

The existing `retrieve(user_id, query)` method remains unchanged for legacy
keyword-retrieval callers. `retrieve_all` has a compatibility implementation on
the abstract base class so existing test doubles that only implement
`retrieve` remain usable.

The production `InMemoryMemoryProvider` adapter overrides `retrieve_all` and
uses `MemoryService.list_memories(user_id)`. Despite its historical name, this
adapter may be backed by the production SQLite service.

## AgentContext and Orchestrator

`AgentContext.memories` already provides the required memory-context field.
Adding a second `memory_context` field would create two sources of truth, so the
existing field is retained unchanged.

`ConversationOrchestrator.reason()` changes to:

```text
MemoryProvider.retrieve_all(state.user_id)
    -> AgentContext.memories
    -> AgentBrain
    -> Prompt Formatter
    -> LLM
```

The legacy `handle()` method continues to use query-based `retrieve`; its
behavior is outside this migration and remains unchanged.

## Memory Formatting

The production provider converts each `MemoryItem` into a prompt-safe string.

For an explicit business key:

```text
name: 黄郝辉
preference: AI
```

The compatibility `remember()` method uses the generated `memory_id` as its
key. When `memory.key == memory.memory_id`, the provider outputs only the value:

```text
我叫黄郝辉
```

This avoids exposing infrastructure UUIDs to the model. Formatting is a
read-only transformation and does not mutate persisted Memory snapshots.

## Prompt Formatting

When memories are present, the formatter emits:

```text
User Memory:
- name: 黄郝辉
- preference: AI
```

When memories are empty, the existing empty section remains:

```text
Memories:
```

This preserves the no-Memory Prompt behavior while providing a clear,
structured section when stable user context exists.

## Ordering and User Isolation

Both stores return Memory using:

```text
created_at DESC
memory_id DESC
```

The secondary key makes equal timestamps deterministic across store instances.
Every list operation filters by the exact system-supplied `user_id`; no Memory
from another user is included.

No limit, relevance ranking, time decay, or context-window trimming is applied
in this foundation stage.

## Failure Semantics

Memory retrieval failures propagate unchanged through the Orchestrator. The
system does not hide a persistence failure, fabricate an empty Memory result,
or silently fall back to keyword retrieval.

An empty result is valid and produces the legacy empty-Memory Prompt.

## Testing Strategy

TDD coverage includes:

- SQLite and in-memory ordering by `created_at DESC, memory_id DESC`;
- full retrieval for one user;
- strict cross-user isolation;
- explicit key/value formatting;
- UUID compatibility-key formatting;
- preservation of legacy keyword `retrieve`;
- Orchestrator use of `retrieve_all` rather than the current message;
- `User Memory` Prompt formatting;
- unchanged empty-Memory Prompt behavior;
- AgentBrain integration with Memory that has no keyword overlap with the
  current question;
- complete backend regression testing.

## Scope Boundaries

This stage does not implement:

- automatic Memory extraction or persistence;
- embeddings;
- vector databases;
- RAG;
- relevance ranking;
- Memory limits or context-window trimming;
- time decay or importance scoring;
- changes to AgentLoop, AgentController, Runtime, Conversation, Task, or
  Companion lifecycle behavior.
