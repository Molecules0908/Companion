# Companion Backend Memory Architecture

## Document Status

- Scope: Companion Backend Memory architecture
- Basis: current source under `backend/`
- Current sections: behavior implemented and wired in the repository
- Future sections: design recommendations only

This document describes the existing Memory implementation and recommends an incremental path toward a unified Memory Intelligence system. It does not introduce a new Memory model, database schema, vector database, RAG pipeline, cache, or prompt change.

## 1. Current Memory Architecture

### 1.1 Production Memory architecture: `app.memory`

`app.memory` is the primary production Memory architecture. The current Runtime Builder constructs and wires its SQLite Repository, Service, Provider, and Intelligence components.

```text
Memory
    ↓
MemoryRepository
    ↓
SQLiteMemoryRepository
    ↑
MemoryService
    ↑
AgentMemoryProvider / MemoryIntelligenceService
```

#### Memory entity

`app.memory.models.Memory` is an immutable, keyword-only, slotted dataclass representing one persisted Memory snapshot.

| Field | Type | Meaning |
| --- | --- | --- |
| `id` | `str` | UUID-based Memory identifier |
| `type` | `MemoryType` | Stable Memory category |
| `content` | `str` | Non-empty Memory content |
| `importance` | `float` | Validated score from `0.0` to `1.0` |
| `created_at` | timezone-aware `datetime` | Creation time, normalized to UTC |
| `updated_at` | timezone-aware `datetime` | Last update time, normalized to UTC |
| `metadata` | immutable mapping | JSON-compatible auxiliary fields |

Metadata is recursively frozen: mappings become read-only mapping proxies and lists/tuples become tuples. Unsupported values, non-string mapping keys, and non-finite numbers are rejected.

The current `MemoryType` values are:

- `preference`
- `fact`
- `experience`
- `relationship`
- `instruction`
- `identity`
- `goal`
- `habit`

The entity also exposes `memory_id`, `key`, `value`, and `category` compatibility views for callers written against the previous `MemoryItem` representation.

#### MemoryRepository

`app.memory.repository.MemoryRepository` is a database-neutral Protocol with:

- `save(memory)`
- `get(memory_id)`
- `search(query, user_id=None, limit=10)`
- `delete(memory_id)`

The domain and service layers do not depend directly on SQLite.

#### SQLiteMemoryRepository

`app.memory.sqlite_repository.SQLiteMemoryRepository` is the active persistent implementation used by the production Runtime Builder.

It creates the following current schema:

```sql
memory_entries (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    content TEXT NOT NULL,
    importance REAL NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    metadata_json TEXT NOT NULL
)
```

It also creates:

- `memory_schema_migrations`, used for its built-in legacy import marker;
- an index ordered by `importance DESC, updated_at DESC`.

User ownership is currently stored inside `metadata_json` as `user_id`, rather than in a dedicated `memory_entries` column. User filtering uses SQLite `json_extract(metadata_json, '$.user_id')`.

`save()` performs an upsert by Memory `id`. Timestamps are stored as ISO strings, type is stored as its enum value, and immutable metadata is converted back to JSON-compatible lists and objects.

The Repository can import records from the legacy `memory_items` table once. Imported rows become the new `Memory` shape with default importance `0.5` and legacy `user_id`, `key`, and `category` values recorded in metadata.

#### MemoryService

`app.memory.service.MemoryService` owns application-level creation, retrieval, deletion, and compatibility operations.

Its primary operations are:

- `create_memory()`
- `save_memory()`
- `get_memory()`
- `search_memories()`
- `delete_memory()`
- `list_memories()`

It also supports compatibility calls:

- `remember(content, user_id)`
- `recall(keyword, user_id)`
- legacy `key`, `value`, and `category` parameters to `create_memory()`.

When supplied, `user_id`, legacy key, and legacy category are written into metadata before the immutable entity is created and persisted.

#### AgentMemoryProvider

`app.memory.provider.AgentMemoryProvider` implements the Agent-facing `app.core.contracts.memory.MemoryProvider` contract.

It offers:

- `retrieve(user_id, query)`: query-aware repository search;
- `retrieve_all(user_id)`: empty-query search for the user's top memories.

Both methods default to a limit of 10. Returned `Memory` entities are converted to Agent-facing strings:

- legacy keyed records: `key: content`;
- compatibility plain records: raw content;
- new typed records: `[type] content`.

The Agent receives formatted strings, not mutable entities or Repository access.

#### MemoryIntelligenceService

`app.memory.intelligence.MemoryIntelligenceService` already implements a first deterministic Memory Intelligence pipeline:

```text
User text
    ↓
RuleBasedMemoryExtractor
    ↓
MemoryCandidate
    ↓
RuleBasedImportanceEvaluator
    ↓
DefaultMemoryPolicy
    ↓
deduplicate / reinforce / create
    ↓
MemoryService
```

The current rule extractor recognizes explicit user identity, preference, goal, habit, and relationship statements. It rejects configured noise and text containing configured temporary markers.

The evaluator assigns fixed type-based importance scores. The policy saves only allowed types at or above its default `0.6` threshold.

Before creation, the service searches for exact or suffix-compatible content. Existing Memory is reinforced instead of duplicated. Reinforcement raises importance by `0.1`, capped at `1.0`, and records reinforcement count and timestamp in metadata.

`MemoryLifecycleService` also supports explicit importance updates and decay. These operations exist, but there is no current automatic scheduler, retention job, or deletion policy that invokes decay across the stored collection.

### 1.2 Compatibility Memory architecture

`app.core.memory` and `app.modules.memory` remain as compatibility layers. They are not the primary production Memory architecture created by `build_runtime()`.

#### `app.core.memory`

This package contains the older immutable `MemoryItem` model:

| Field | Meaning |
| --- | --- |
| `memory_id` | Identifier |
| `user_id` | User owner |
| `key` | Stable legacy key |
| `value` | Legacy content |
| `category` | Legacy category string |
| `created_at` / `updated_at` | UTC timestamps |

It also contains the old `MemoryCandidate` with `key`, `value`, and a restricted category set: `profile`, `preference`, and `interest`.

#### `app.modules.memory`

This package contains:

- `MemoryStore`, the legacy storage interface;
- `SQLiteMemoryStore`, which owns the legacy `memory_items` table;
- `InMemoryMemoryStore`;
- the old `MemoryService` for `MemoryItem` operations;
- old rule and mock extractors;
- an in-memory Provider adapter.

The old rule extractor returns legacy candidates with key/value/category fields. It remains used as a compatibility input at the Chat boundary.

The new `MemoryService.create_memory()` deliberately accepts these legacy fields, allowing old extraction results to be stored in the new `Memory` Repository without making `MemoryItem` the production entity.

### 1.3 Current ownership summary

| Concern | Current production owner | Compatibility presence |
| --- | --- | --- |
| Domain entity | `app.memory.Memory` | `app.core.memory.MemoryItem` |
| Repository contract | `app.memory.MemoryRepository` | `app.modules.memory.MemoryStore` |
| SQLite storage | `SQLiteMemoryRepository` / `memory_entries` | `SQLiteMemoryStore` / `memory_items` |
| Agent adapter | `AgentMemoryProvider` | `InMemoryMemoryProvider` |
| Intelligence | `MemoryIntelligenceService` | legacy Chat rule extractor |
| Runtime construction | `app.core.runtime.builder` | legacy classes not selected by the production builder |

## 2. Current Data Flow

### 2.1 Production construction

The Runtime Builder creates:

```text
SQLiteMemoryRepository(settings.memory_database_path)
    ↓
MemoryService
    ├── AgentMemoryProvider
    └── MemoryIntelligenceService
```

The Provider is supplied to both `ConversationOrchestrator` and the production `ContextAssembler`. The Intelligence service remains supplied to the Orchestrator as a separate write/evaluation capability.

The same `MemoryService` can also be supplied to `ChatService`. Despite ChatService's compatibility-facing imports and extractor, the concrete production service can be the new `app.memory.MemoryService` because its creation API accepts the old key/value/category shape.

### 2.2 Memory creation path A: ChatService compatibility extraction

At the start of `ChatService.chat()`:

```text
User message persisted
    ↓
legacy RuleBasedMemoryExtractor.extract(message, user_id)
    ↓
legacy MemoryCandidate(key, value, category)
    ↓
new MemoryService.create_memory(
    user_id, key, value, category
)
    ↓
new Memory entity
    ↓
SQLiteMemoryRepository
```

This occurs before `CompanionProfile` loading and before Agent/LLM execution.

Extraction failures are caught and logged. Candidate persistence happens outside that extraction `try` block, so a `create_memory()` failure is not locally converted to fail-open by `_extract_and_persist_memories()`.

No Memory is currently extracted from the final Assistant reply by this path.

### 2.3 Memory creation path B: Memory Intelligence

At the start of every `ConversationOrchestrator.reason()` call:

```text
current user message
    ↓
MemoryIntelligenceService.process(user_id, message)
    ↓
extract → evaluate → policy
    ↓
search duplicate
    ├── found: reinforce existing Memory
    └── absent: create new Memory
```

The Orchestrator catches and logs exceptions from this complete Intelligence call, so this path is fail-open relative to Agent reasoning.

`AgentLoop` may call `reason()` multiple times when tools are used. Therefore the Intelligence pipeline may process the same user message more than once in one chat request. Its current content check and reinforcement behavior limit exact duplicates, but repeated processing can reinforce the same record multiple times.

No Memory is currently extracted from the final Assistant reply by `MemoryIntelligenceService`; its input is the current user message.

### 2.4 Storage and search

The production Repository searches only `content`. Query parsing uses ASCII word tokens and Chinese bigrams. Search terms are joined with `OR` and translated into case-insensitive SQL `LIKE` predicates.

Results are filtered by `metadata_json.user_id` when supplied, then ordered by:

1. `importance DESC`;
2. `updated_at DESC`;
3. limited by the caller.

There is no semantic embedding, vector index, full-text search index, type-aware score, explicit recency score, or diversity policy in the current implementation.

### 2.5 Retrieval into AgentContext

The production `ContextAssembler` currently calls:

```python
memory.retrieve_all(user_id=state.user_id)
```

`AgentMemoryProvider.retrieve_all()` performs an empty-query search and returns at most 10 memories ordered by importance and update time.

Consequently, current production Agent retrieval is not query-aware: the current user message is not supplied to Memory search by `ContextAssembler`. The Provider has a query-aware `retrieve()` method, but the assembler does not use it.

The resulting formatted strings become `AgentContext.memories`:

```text
SQLiteMemoryRepository
    ↓
MemoryService.search_memories("", user_id, limit=10)
    ↓
AgentMemoryProvider formats Memory values
    ↓
ContextAssembler
    ↓
AgentContext.memories
    ↓
build_prompt_context()
    ↓
"User Memory" prompt section
    ↓
LLM
```

Because the Runtime Builder now injects `ContextAssembler`, this is the default Agent Runtime path. The Orchestrator's old fallback branch remains available for compatibility and also uses `retrieve_all()`.

## 3. Current Problems

### 3.1 Two extraction paths process the same user message

ChatService's legacy extractor and `MemoryIntelligenceService` can both process a single incoming user message.

They use different candidate models, category vocabularies, extraction rules, and formatting conventions. This creates several risks:

- semantically duplicate Memory with different content shapes;
- two separate policies for what deserves persistence;
- inconsistent importance because the compatibility path defaults to `0.5` while Intelligence assigns type-based scores;
- different error boundaries;
- more difficult reasoning about exactly when a Memory was created.

### 3.2 Memory Intelligence may run more than once per request

It is invoked at the start of every `reason()` call rather than once at the request boundary. Tool loops can therefore repeat extraction and reinforcement for the same user message.

### 3.3 Runtime retrieval is not query-aware

Although `AgentMemoryProvider.retrieve(user_id, query)` exists, the active assembler calls `retrieve_all()`. The Agent receives the ten highest-importance/recently-updated Memory values rather than the ten most relevant to the current message.

### 3.4 Ranking is incomplete

The current query path filters on keyword matches and orders by importance and update time. It does not calculate a combined relevance score. An old but high-importance partial match can outrank a more relevant record, and empty-query retrieval cannot measure relevance at all.

### 3.5 No bounded growth policy is active

The lifecycle service supports manual decay, but there is no active policy for:

- per-user or per-type budgets;
- event expiration;
- consolidation of repeated events;
- archival;
- deletion below a retention threshold;
- protection of high-value stable facts while pruning low-value entries.

Content-level deduplication reduces exact repeats but does not bound semantically similar or contradictory records.

### 3.6 Write boundaries differ from state Candidate commits

Memory can be persisted before the LLM is called, and Intelligence can persist during Agent reasoning. It is not committed only after a successful Assistant message.

This differs from Companion Emotion and Avatar Candidate semantics. A failed LLM call does not roll back Memory already written from the user's message.

This is not automatically incorrect: a user fact can be valid even if the Assistant fails. However, the behavior must be an explicit Memory policy rather than an accidental consequence of call placement.

### 3.7 User ownership is metadata-based

The new Repository stores `user_id` in JSON metadata. This is compatible and functional, but it makes user isolation and indexing less explicit than a dedicated schema field. This document does not propose a schema change in the current stage.

### 3.8 Contradictions are not resolved

The current duplicate check detects equal or suffix-compatible content. It does not supersede an older profile value when the user corrects it, retain provenance between versions, or mark conflicting facts as inactive.

## 4. Memory Boundary Design

### 4.1 Domain boundaries

The following questions define ownership:

| Domain | Question answered | Examples |
| --- | --- | --- |
| Identity | “Companion 是谁？” | Companion name, traits, behavior rules, Voice/Avatar references |
| Memory | “用户过去发生了什么？” | User facts, preferences, goals, experiences, notable events |
| Relationship | “双方关系如何变化？” | Familiarity, trust, affection, interaction count |
| Emotion | “当前状态如何？” | Current Companion emotion toward the user; detected current user emotion |
| Conversation | “现在正在说什么？” | Current message and recent dialogue window |

Memory must not become a second Companion Identity source. A `MemoryType.IDENTITY` value currently means a durable fact about the user, not the canonical `CompanionProfile`.

Memory can record evidence relevant to another domain without owning that domain's current state. For example, a meaningful shared event can be Memory while the numerical trust value remains Relationship state.

### 4.2 Future Memory categories

These categories are a Future semantic design. They can initially map onto existing `MemoryType` values and metadata; this document does not add fields or enum values.

#### Profile Memory

Purpose: stable user facts.

Examples:

- user's name;
- birthday, when the user explicitly wants it remembered;
- stable interests;
- occupation or long-term background.

Boundary: this describes the user. It does not describe who the Companion is and must not replace `CompanionProfile`.

Likely current mapping: `IDENTITY` or `FACT`, with explicit metadata distinguishing user-profile semantics.

#### Preference Memory

Purpose: user choices that should influence future interaction.

Examples:

- preferred music;
- desired response style;
- preferred reminder or communication habits;
- likes and dislikes.

Likely current mapping: `PREFERENCE`, with `HABIT` used for repeated user routines where appropriate.

#### Event Memory

Purpose: experiences or events that can matter in later conversations.

Examples:

- an exam result;
- starting a new job;
- an upcoming trip;
- completing an important project.

Likely current mapping: `EXPERIENCE` or `FACT`.

Event Memory normally needs stronger recency and retention policy than Profile Memory. “今天考试失败” may be important for near-term support but should not remain equally prominent forever.

#### Relationship Memory

Purpose: notable relational episodes and shared milestones.

Examples:

- first introduction;
- a meaningful promise;
- an important shared experience;
- an explicit boundary stated by the user.

Boundary: Relationship Memory records what happened. `RelationshipState` remains the sole owner of familiarity, trust, affection, interaction count, and their updates.

Likely current mapping: `RELATIONSHIP`.

#### Emotion Memory

Purpose: durable emotional events when future recall is beneficial and appropriate.

Examples:

- the user disclosed a recurring anxiety trigger;
- a major event had lasting emotional significance;
- the user explicitly requested follow-up about an emotional experience.

Boundary: Emotion Memory records a meaningful past emotional event. It must not persist the request-level Companion Emotion Candidate or replace either Companion `EmotionState` or current user emotion detection.

Likely current mapping: `EXPERIENCE` with emotion-related metadata. This does not require a new Memory type in the first migration phase.

### 4.3 What should be remembered

A Future policy should prefer information that is:

- explicitly stated by the user;
- stable or likely to remain useful;
- relevant to future support or personalization;
- a meaningful goal, habit, preference, boundary, or relationship milestone;
- an event requiring later follow-up;
- explicitly requested to be remembered;
- supported by clear provenance and user ownership.

### 4.4 What should not be remembered

A Future policy should reject or tightly constrain:

- greetings, acknowledgements, filler, and ordinary transient chat;
- information that only matters to the current turn;
- speculative inferences presented as facts;
- raw Assistant-generated claims about the user;
- passwords, credentials, tokens, or authentication secrets;
- unnecessary sensitive personal information;
- raw current Emotion or Avatar Candidate state;
- duplicate or trivially rephrased content;
- temporary tool output unless it represents a durable user fact or explicit follow-up item.

Sensitive Memory needs explicit product policy, user visibility, correction, and deletion controls before broader automatic extraction is enabled.

## 5. Future Memory System

> **Future / Planned:** The architecture in this section is not implemented by this document.

### 5.1 Target pipeline

```text
Memory Creation
    ├── normalize candidate
    ├── classify semantic category
    ├── evaluate importance
    ├── apply privacy and retention policy
    └── detect duplicate / contradiction
          ↓
Memory Storage
    ├── canonical app.memory.Memory
    ├── MemoryRepository
    └── SQLiteMemoryRepository initially
          ↓
Memory Retrieval
    ├── current user message
    ├── user_id
    └── optional retrieval intent
          ↓
Memory Ranking
    ├── keyword relevance
    ├── importance
    ├── recency
    └── type policy
          ↓
ContextAssembler
          ↓
AgentContext.memories
          ↓
Prompt Formatter
          ↓
LLM
```

### 5.2 One canonical creation pipeline

Future creation should converge on `MemoryIntelligenceService` and the canonical `app.memory.MemoryCandidate` / `Memory` model.

The compatibility Chat extractor should eventually become an Adapter into that pipeline or be retired after equivalent behavior is covered. ChatService should not independently decide persistence policy.

The initial unification should remain deterministic and local. It should not require an LLM extractor.

### 5.3 Write timing policy

Memory should keep an explicit boundary distinct from Emotion Candidate commits.

Recommended Future rule:

- user-authored durable facts may be persisted after the User message itself is successfully stored, even if Assistant generation later fails;
- Assistant text alone must not become a fact about the user;
- Memory derived from a completed conversational outcome should be committed only after the relevant Assistant message is stored;
- extraction and persistence should run once per chat request, not once per tool-loop reasoning step;
- failures should be logged and fail-open for Chat unless the product explicitly promises a successful “remember this” command.

This preserves truthful user input while avoiding repeated writes and accidental Assistant hallucination persistence.

### 5.4 Retrieval and ranking

The Future retrieval strategy should use:

```text
keyword relevance
    + importance
    + recency
    + type policy
```

#### Keyword relevance

Reuse and improve the current local tokenizer/search semantics. Query-aware retrieval must receive the current user message instead of always using an empty query.

#### Importance

Preserve the current validated `0.0–1.0` importance field. Stable Profile and explicit instruction Memory can receive higher retention weight than ordinary events.

#### Recency

Use `updated_at` or an explicit access/reinforcement timestamp as a ranking factor. Recency should matter more for events than for stable Profile facts.

#### Type policy

Apply different ranking and quota rules by semantic category. For example:

- Profile Memory: high stability, low decay;
- Preference Memory: high reuse, moderate reinforcement;
- Event Memory: stronger recency, consolidation or expiration;
- Relationship Memory: milestone relevance without replacing RelationshipState;
- Emotion Memory: careful eligibility and time-sensitive ranking.

The first implementation can produce a deterministic combined score in application code. It does not require a vector database, embedding service, or RAG framework.

### 5.5 Growth control

A Future bounded-growth policy should combine:

- exact and normalized deduplication;
- contradiction/supersession links for changed Profile and Preference values;
- reinforcement rather than duplicate insertion;
- per-user and per-category active-memory budgets;
- event aging and decay;
- consolidation of repeated low-value events into a summary Memory;
- archival or deletion thresholds;
- protection for explicit user instructions and high-value stable facts;
- user-facing deletion and correction operations before broad automatic retention.

Automatic decay must never blindly reduce all types equally. A birthday and a temporary event require different lifecycle policies.

### 5.6 How Memory should affect replies

Memory should influence replies only through an explicit retrieved context subset:

- selected values enter `AgentContext.memories`;
- the Prompt Formatter presents them as user Memory;
- the LLM uses them as background context, not unquestionable system instructions;
- type and provenance should eventually allow the formatter or Agent policy to distinguish facts, preferences, instructions, and uncertain events;
- irrelevant Memory should remain outside the context window.

The system should not insert the user's entire Memory history into every prompt.

## 6. ContextAssembler Integration

### 6.1 Current integration

The production Runtime Builder now creates `ContextAssembler` with the existing `AgentMemoryProvider`. During each `assemble()` call, the assembler retrieves Memory and assigns the formatted values to the existing `AgentContext.memories` field.

Current:

```text
ContextAssembler
    ↓ retrieve_all(user_id)
AgentMemoryProvider
    ↓ search_memories("", user_id, limit=10)
SQLiteMemoryRepository
    ↓ importance/update ordering
formatted list[str]
    ↓
AgentContext.memories
```

The Orchestrator fallback path remains but is not the production default.

### 6.2 Future integration

Future query-aware integration should become:

```text
ContextAssembly request
    ├── user_id
    └── current message
          ↓
Memory Retrieval Service / Provider
    ↓ keyword candidates
Memory Ranking
    ├── relevance
    ├── importance
    ├── recency
    └── type policy
          ↓ bounded formatted results
ContextAssembler
    ↓
existing AgentContext.memories
```

`ContextAssembler` should remain an assembly layer. It must not:

- create or persist Memory;
- own ranking algorithms internally;
- access SQLite directly;
- run lifecycle jobs;
- mutate Memory entities;
- become a second Memory Service.

Retrieval and ranking should remain behind a replaceable Provider boundary. The assembler should only pass the request query and consume the result.

### 6.3 Request and tool-loop semantics

Future integration must explicitly decide whether retrieval happens once per chat request or once per reasoning step.

Recommended split:

- creation/intelligence processing: once per user request;
- persisted Memory snapshot retrieval: once per request unless an Agent tool changes Memory;
- tool-loop contexts: reuse the request Memory snapshot while continuing to add tool observations;
- explicit Memory-changing tools: invalidate and retrieve again through a defined signal.

This avoids repeated extraction and unnecessary database searches without adding a general cache system.

## 7. Migration Plan

### Phase 1: Characterize and document Current behavior

- Preserve `app.memory` as the production architecture.
- Keep compatibility models and stores operational.
- Add tests documenting both creation paths, tool-loop repetition, formatting, retrieval ordering, and failure behavior.

Status: Current foundation exists; additional characterization is Future.

### Phase 2: Establish one request-level Memory Intelligence entry

- Move production Intelligence invocation from each `reason()` step to one request-level boundary.
- Define whether durable user-authored facts persist immediately after User-message storage.
- Retain Chat fail-open behavior for automatic extraction.
- Keep `MemoryService` and Repository unchanged initially.

Status: Future.

### Phase 3: Adapt or retire the legacy Chat extraction path

- Route legacy extractor output through the canonical Intelligence policy, or replace it with the canonical extractor after behavior tests pass.
- Stop allowing two independent policies to write the same user message.
- Keep legacy models and SQLite import only as compatibility boundaries until old data and callers are accounted for.

Status: Future.

### Phase 4: Introduce query-aware ranked retrieval

- Change the Agent-facing retrieval call to use the current message.
- Rank keyword candidates using importance, recency, and type policy.
- Preserve the existing `AgentContext.memories` schema and Prompt Formatter.
- Add deterministic retrieval-quality fixtures before considering semantic search.

Status: Future.

### Phase 5: Add lifecycle and bounded-growth policy

- Define per-category retention behavior and budgets.
- Add contradiction handling and supersession.
- Schedule decay or consolidation outside request-critical Agent reasoning.
- Add explicit deletion and correction workflows.

Status: Future.

### Phase 6: Remove obsolete compatibility implementation

- Remove `MemoryItem`, old Store, and old extractor only after production callers and legacy database import are no longer needed.
- Keep migration tests for existing databases.
- Maintain `app.memory.Memory` and `MemoryRepository` as the single source of Memory truth.

Status: Future.

### Explicit non-goals

This migration does not require or authorize:

- a vector database;
- embeddings;
- RAG;
- cloud synchronization;
- a new database schema in the current stage;
- changes to `AgentContext`;
- Prompt Formatter changes;
- treating Relationship or Emotion state as generic Memory;
- copying Companion Identity into Memory.
