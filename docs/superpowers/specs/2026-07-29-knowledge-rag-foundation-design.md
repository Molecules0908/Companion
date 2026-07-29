# v0.38 Knowledge / RAG Foundation Design

## Goal

Add a replaceable external-knowledge context pipeline to Agent reasoning
without implementing embeddings, vector storage, semantic retrieval, or a
complete RAG system.

```text
KnowledgeDocument
    -> KnowledgeChunker
    -> KnowledgeChunk
    -> KnowledgeRetriever
    -> ConversationOrchestrator
    -> AgentContext
    -> Prompt
```

AgentBrain receives knowledge only through AgentContext and never accesses a
knowledge source directly.

## Core Models

`KnowledgeDocument` is a frozen, keyword-only dataclass with exactly:

- `document_id`, default UUID4 string
- `title: str`
- `content: str`

`KnowledgeChunk` is a frozen, keyword-only dataclass with exactly:

- `chunk_id`, default UUID4 string
- `content: str`
- `source: str`

No timestamp, metadata, order, document ID, path, or URL field is added.

`KnowledgeChunk.source` is the originating document title. It exists for
human-readable Prompt attribution. `document_id` remains the document's
identity and is not copied into a Chunk.

## Chunker Contract and Implementation

Core defines:

```python
class KnowledgeChunker(Protocol):
    def chunk(
        self,
        document: KnowledgeDocument,
    ) -> list[KnowledgeChunk]:
        ...
```

`SimpleChunker(chunk_size, overlap=0)` uses Python character positions.
It validates:

- `chunk_size > 0`
- `overlap >= 0`
- `overlap < chunk_size`

The step is `chunk_size - overlap`. Empty content returns a new empty list.
The final short slice is preserved. Text is not trimmed, normalized, or
otherwise changed. Every generated Chunk receives a fresh UUID and
`source=document.title`.

## Retriever Contract and Implementation

Core defines:

```python
class KnowledgeRetriever(Protocol):
    def retrieve(
        self,
        query: str,
        limit: int = 5,
    ) -> list[KnowledgeChunk]:
        ...
```

`KeywordRetriever` defensively copies its constructor list.

Retrieval:

1. Applies `query.strip().casefold()`.
2. Returns a new empty list for blank query or `limit <= 0`.
3. Splits on whitespace.
4. Removes duplicate keywords while preserving their first order.
5. Searches only `chunk.content.casefold()`.
6. Scores a Chunk by the sum of each keyword's substring occurrence count.
7. Filters out zero scores.
8. Sorts by score descending.
9. Preserves constructor input order for equal scores.
10. Returns at most `limit` Chunks in a new list.

It does not search source or chunk ID and performs no tokenization,
synonyms, semantic ranking, or source weighting.

## AgentContext and Prompt

AgentContext adds:

```python
knowledge_context: list[KnowledgeChunk] = field(
    default_factory=list
)
```

This preserves existing constructors.

When nonempty, Prompt formatting preserves Retriever order:

```text
Relevant Knowledge:
Source: Companion Guide
Content:
first content

Source: FAQ
Content:
second content
```

When empty, the entire section is omitted and the previous Prompt is
unchanged. Memory, recent conversation, Companion emotion, current user
emotion, and knowledge can coexist.

## Orchestrator Integration

ConversationOrchestrator adds:

```python
knowledge_retriever: KnowledgeRetriever | None = None
```

During `reason()`:

```python
knowledge_context = (
    knowledge_retriever.retrieve(
        state.user_message,
        limit=5,
    )
    if knowledge_retriever is not None
    else []
)
```

The resulting list enters AgentContext unchanged. The Orchestrator does not
access documents, stores, databases, or chunking logic.

An absent Retriever preserves old behavior. An exception from a configured
Retriever propagates unchanged; it is not converted to empty knowledge.

## Assembly Boundary

This version does not modify Builder, Runtime, or Container. There is no
production document-loading lifecycle or Chunk source yet. Tests explicitly
inject KeywordRetriever into ConversationOrchestrator.

## Testing Strategy

TDD coverage includes:

- model UUIDs, frozen behavior, keyword-only construction, and exact fields
- normal and overlapping chunking
- short final chunks, empty content, whitespace preservation, source, IDs,
  and parameter validation
- Retriever defensive copying, query normalization, duplicate terms,
  occurrence scoring, filtering, stable ordering, and limits
- AgentContext compatibility
- Prompt omission, formatting, and Retriever order
- Orchestrator configured/unconfigured behavior and exception propagation
- simultaneous Memory, Conversation, Companion Emotion, User Emotion, and
  Knowledge Prompt context
- full backend and frontend regression

## Non-Goals

This version does not implement:

- embeddings
- vector databases
- semantic search
- reranking
- PDF or OCR parsing
- document persistence
- RAG ranking
- source weighting
- Prompt context compression
