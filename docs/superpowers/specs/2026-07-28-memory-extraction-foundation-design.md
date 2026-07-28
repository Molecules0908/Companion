# v0.34.1 Memory Extraction Foundation Design

## Goal

Create the write half of the Companion Memory lifecycle. Explicit facts in a
user chat message are converted into immutable Memory candidates and persisted
through the existing MemoryService before the Agent generates its reply.

The complete lifecycle becomes:

```text
User message
    -> MemoryExtractor
    -> MemoryService
    -> MemoryStore
    -> later MemoryProvider.retrieve_all
    -> AgentContext.memories
    -> AgentBrain Prompt
```

## Domain Model

Add an immutable, keyword-only `MemoryCandidate` with:

```python
key: str
value: str
category: str
```

`key` and `value` must not be empty or whitespace-only. `category` must be one
of:

- `profile`
- `preference`
- `interest`

Invalid values raise an explicit `ValueError`.

The candidate does not store a user ID, Service, Store, LLM, runtime object, or
request state. The system-supplied user ID is applied only when ChatService
persists a candidate.

## Extractor Contract

Add a replaceable `MemoryExtractor` protocol:

```python
def extract(
    self,
    message: str,
    user_id: str,
) -> list[MemoryCandidate]
```

The user ID is request context for future implementations. The rule-based
implementation does not copy it into a candidate and does not infer identity
from message content.

Two implementations are provided:

- `RuleBasedMemoryExtractor` for production;
- `MockMemoryExtractor` for deterministic tests and replacement verification.

Neither implementation depends on MemoryService, MemoryStore, Agent, Runtime,
or an LLM.

## Rule-Based Extraction

The production extractor trims surrounding whitespace and common trailing
sentence punctuation before applying one exact prefix rule.

Supported rules:

| Prefix | Key | Category | Value |
| --- | --- | --- | --- |
| `我叫` | `name` | `profile` | text after prefix |
| `我的名字是` | `name` | `profile` | text after prefix |
| `我喜欢` | `interest` | `interest` | text after prefix |
| `我希望你` | `preference` | `preference` | text after prefix |
| `以后请` | `preference` | `preference` | text after prefix |

Examples:

```text
我叫黄郝辉              -> name: 黄郝辉
我喜欢研究AI            -> interest: 研究AI
我希望你回答温柔一点     -> preference: 回答温柔一点
以后请简洁回答           -> preference: 简洁回答
```

If the captured value becomes empty after trimming, the message produces no
candidate. Unrelated messages return a new empty list.

The implementation does not perform fuzzy matching, long-text scanning,
combined inference, summarization, relationship inference, or emotion
extraction.

## Mock Extractor

`MockMemoryExtractor` receives a candidate list or an exception at
construction. Each call records the exact message and system user ID. A
successful call returns a new list containing the configured immutable
candidates, preventing callers from mutating the Mock's list container.

## ChatService Integration

ChatService gains optional, backward-compatible dependencies:

```python
memory_extractor: MemoryExtractor | None = None
memory_service: MemoryService | None = None
```

Extraction is enabled only when both dependencies are configured. The request
order is:

```text
save user ConversationMessage
    -> extract candidates
    -> persist candidates in source order
    -> load CompanionProfile
    -> bind CompanionExecutionContext
    -> AgentController.run
    -> reset context
    -> save assistant ConversationMessage
```

Each candidate is persisted through:

```python
memory_service.create_memory(
    user_id=user_id,
    key=candidate.key,
    value=candidate.value,
    category=candidate.category,
)
```

ChatService never accesses SQLite or MemoryStore.

## Failure Semantics

Extractor failure:

- catch the exception;
- record it with `logger.exception`;
- continue to the Agent;
- do not create Memory candidates.

MemoryService persistence failure:

- propagate the original exception;
- do not call the Agent;
- do not save an assistant message;
- retain the already persisted user message;
- retain any earlier candidates saved during the same request;
- do not roll back or retry.

Agent and Companion failures retain their existing behavior.

The Service does not store a last-error value, mutate global state, or use
request-shared mutable state.

## Production Assembly

The only Builder exception is `build_chat_service()`. It creates one
`RuleBasedMemoryExtractor` and receives the already constructed
`runtime.orchestrator.memory.service`.

Container passes that existing service into `build_chat_service()`. The
assembly must not create a second MemoryStore or MemoryService.

`build_runtime()` and the Runtime class remain unchanged.

## Testing Strategy

TDD coverage includes:

- MemoryCandidate immutability;
- empty key/value validation;
- category validation;
- every supported rule and prefix;
- surrounding whitespace and trailing punctuation;
- empty capture and unrelated-message behavior;
- Mock call recording, fresh list return, and configured failure;
- ChatService event order;
- exact system user ID persistence;
- Extractor failure logging followed by normal Agent execution;
- MemoryService failure propagation before Agent execution;
- preservation of user messages and partial candidate saves;
- old ChatService construction without Memory dependencies;
- Builder/Container reuse of the existing MemoryService;
- two-turn `/chat` integration: first turn saves `name: 黄郝辉`; second turn
  includes it under `User Memory` in the AgentBrain/GLM Prompt;
- complete backend regression testing.

## Scope Boundaries

This stage does not implement:

- LLM-backed Memory extraction;
- automatic summarization;
- embeddings;
- vector databases;
- RAG;
- Memory consolidation or deduplication;
- Memory ranking;
- context-window trimming;
- changes to AgentLoop, AgentController, Runtime, Orchestrator reasoning,
  LLMProvider, Vision, or Voice.
