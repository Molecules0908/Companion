# Companion Memory Lifecycle Architecture v0.1

## Document Status

- Scope: Companion Backend `app.memory` lifecycle analysis and Future design
- Current sections: based on the current repository code
- Future sections: design only, not implemented
- Selected direction: Metadata-first Memory Lifecycle

This document does not modify the `Memory` schema, SQLite schema, Repository, Retriever, ContextAssembler, AgentContext, or Prompt Formatter. Lifecycle states and metadata keys described as Future are not current runtime capabilities.

## 1. Current Memory Lifecycle

### 1.1 Memory entity

The production Memory entity is `app.memory.models.Memory`, an immutable, keyword-only, slotted dataclass.

| Field | Type | Current lifecycle role |
| --- | --- | --- |
| `id` | `str` | Stable Memory identifier |
| `type` | `MemoryType` | Category used by Policy and Retrieval weighting |
| `content` | `str` | Stored user-related fact or event text |
| `importance` | `float` | Mutable-through-replacement ranking strength from `0.0` to `1.0` |
| `created_at` | timezone-aware `datetime` | Original creation time, normalized to UTC |
| `updated_at` | timezone-aware `datetime` | Last replacement/update time, normalized to UTC |
| `metadata` | immutable mapping | JSON-compatible auxiliary lifecycle and compatibility data |

The entity is frozen. Lifecycle changes currently create a replacement snapshot and save it under the same `id` through `MemoryService.save_memory()`.

### 1.2 Metadata

Metadata is recursively frozen by the entity:

- mappings become read-only mapping proxies;
- lists and tuples become immutable tuples;
- mapping keys must be strings;
- values must be JSON-compatible;
- non-finite floating-point values are rejected.

Current metadata may contain:

- `user_id`;
- legacy `key` and `category` values;
- `compatibility_format`;
- extractor metadata;
- `reinforcement_count`;
- `last_reinforced_at`;
- `decay_count`;
- `last_decayed_at`.

Current code does not define or enforce `lifecycle_state`, `subject_key`, `superseded_by`, `expires_at`, or `archived_at`.

### 1.3 Time fields

`created_at` and `updated_at` must be timezone-aware and are normalized to UTC.

Current semantics:

- creation initializes both timestamps;
- reinforce, importance update, and decay preserve `created_at` and replace `updated_at` with the current UTC time;
- Retrieval uses `updated_at` to calculate recency;
- SQLite search uses `updated_at DESC` after importance ordering.

There is no current `expires_at`, last-access time, archived time, or superseded time.

### 1.4 Importance

Importance is validated between `0.0` and `1.0`.

Current behavior:

- Memory Policy determines initial importance;
- reinforcement raises importance by a default `0.1`, capped at `1.0`;
- decay lowers importance by a default `0.05`, floored at `0.0`;
- explicit importance update is supported;
- Retriever uses importance as 25% of its current deterministic score.

Importance is currently a ranking signal, not a lifecycle state. A Memory with importance `0.0` remains stored and can still be returned unless limited by ranking.

### 1.5 Current MemoryLifecycleService

`app.memory.lifecycle.MemoryLifecycleService` currently exposes:

```text
reinforce(memory_id)
update_importance(memory_id, importance)
decay(memory_id)
```

`reinforce()` records reinforcement count and timestamp in metadata. `decay()` records decay count and timestamp. All operations replace the immutable entity and persist the new snapshot.

There is no scheduled aging process. `decay()` exists only as an explicitly invoked operation.

### 1.6 Current duplicate handling

`MemoryIntelligenceService` currently searches up to 20 keyword matches and treats a result as existing when:

- stored content exactly equals candidate content; or
- candidate content ends with stored content.

An existing Memory is reinforced instead of creating a new record.

This is a narrow content heuristic. It does not normalize punctuation or polarity, derive a stable subject, detect contradiction, or recognize semantic paraphrases.

### 1.7 Current Repository capabilities

`MemoryRepository` supports:

- save/upsert;
- get by identifier;
- search by query, optional user, and limit;
- delete.

It does not support:

- state-filtered queries;
- bulk lifecycle transitions;
- archive operations;
- expiration scans;
- per-type counts;
- conflict queries by subject;
- optimistic concurrency or version checks.

### 1.8 Current Retriever lifecycle behavior

`MemoryRetriever` ranks its complete input list using:

```text
keyword relevance × 0.55
+ importance × 0.25
+ recency × 0.15
+ type weight × 0.05
```

It reads `content`, `importance`, `updated_at`, `type`, and `id`. It does not inspect metadata or filter lifecycle states.

Because no lifecycle state exists today, every Memory supplied by `AgentMemoryProvider` is eligible for ranking, including any record that a Future model might consider superseded, expired, or archived.

## 2. Current Problems

### 2.1 No lifecycle state

The current entity cannot explicitly distinguish an active Memory from one that has been replaced, expired, or archived.

### 2.2 No supersession

When a user changes a fact or preference, the system cannot connect the old and new records. Both may remain independently retrievable.

### 2.3 No conflict resolution

The current equality/suffix check does not detect contradictions such as:

```text
Old: 用户喜欢咖啡
New: 用户不喜欢咖啡
```

Without a shared subject key and value/polarity comparison, the system may retain both as active context.

### 2.4 No expiration

Temporary event Memory has no explicit retention deadline. Importance decay alone does not make a record ineligible.

### 2.5 No archive

The system can delete a Memory, but it cannot remove it from active retrieval while retaining it for history, audit, or later consolidation.

### 2.6 No capacity governance

There is no per-user or per-type capacity. Exact deduplication does not prevent growth from paraphrases, event streams, or changed preferences.

### 2.7 Retriever ignores lifecycle

The Retriever ranks every provided record. It cannot exclude SUPERSEDED, EXPIRED, or ARCHIVED Memory because those states do not yet exist and metadata is not consulted.

### 2.8 Different types need different policies

The current generic `decay(amount=0.05)` treats all Memory identically. Stable user identity, preferences, events, and relationship milestones have different useful lifetimes.

### 2.9 No automated maintenance boundary

There is no scheduled or startup lifecycle maintenance pass. Running maintenance inside Agent reasoning would increase latency and make lifecycle work repeat during tool loops.

## 3. Future Metadata-first Model

> **Future / Planned:** These metadata fields are not implemented or validated today.

The first lifecycle version should use the existing JSON-compatible metadata boundary rather than immediately changing the Memory entity or SQLite table.

### 3.1 Proposed metadata

```json
{
  "lifecycle_state": "active",
  "subject_key": "preference:coffee",
  "superseded_by": null,
  "expires_at": null,
  "archived_at": null
}
```

#### `lifecycle_state`

The persisted lifecycle value:

- `active`
- `superseded`
- `expired`
- `archived`

Missing values in legacy records must be interpreted as `active` during migration compatibility.

#### `subject_key`

A deterministic, user-scoped semantic identity for conflict grouping.

Examples:

- `profile:name`
- `profile:birthday`
- `preference:coffee`
- `preference:response_length`
- `relationship:first_meeting`
- `event:exam:2026-08-06`

The key must not include the `user_id` when the caller already scopes Repository access by user. Cross-user comparison is forbidden.

#### `superseded_by`

The identifier of the new active Memory that replaces this record. It is populated when transitioning an old record from ACTIVE to SUPERSEDED.

The active replacement does not require a backward pointer in v0.1, though provenance metadata may later add one.

#### `expires_at`

An optional UTC ISO 8601 timestamp after which an ACTIVE Memory becomes eligible for EXPIRED transition.

It does not delete the record automatically. A lifecycle maintenance operation performs the state transition.

#### `archived_at`

An optional UTC ISO 8601 timestamp recorded when the Memory enters ARCHIVED.

### 3.2 Compatibility defaults

Future lifecycle readers should use:

```text
missing lifecycle_state → ACTIVE
missing subject_key → no subject-level conflict detection
missing expires_at → no automatic expiration
missing superseded_by → no known replacement
missing archived_at → not archived
```

This allows existing records to remain valid without an immediate database rewrite.

### 3.3 Metadata limitations

Metadata-first is an incremental strategy, not the permanent optimal schema.

Limitations include:

- weaker database constraints;
- harder indexing;
- JSON parsing for state queries;
- no foreign-key integrity for `superseded_by`;
- more complex bulk maintenance;
- risk of malformed metadata unless the Lifecycle Service validates it centrally.

These limitations motivate a later migration to dedicated columns or a lifecycle table after semantics stabilize.

## 4. Memory State Model

### 4.1 ACTIVE

Meaning: eligible for normal Retrieval and reinforcement.

Rules:

- only ACTIVE records enter ordinary Agent Memory retrieval;
- newly accepted Memory starts ACTIVE;
- an ACTIVE record may be reinforced;
- an ACTIVE record may transition to SUPERSEDED, EXPIRED, or ARCHIVED according to policy.

### 4.2 SUPERSEDED

Meaning: retained historical Memory replaced by a newer active record about the same subject.

Rules:

- must contain `superseded_by` pointing to the replacement Memory;
- excluded from normal Retriever input;
- retained for history, correction trace, and possible user review;
- must not be reinforced as the current fact;
- may later transition to ARCHIVED.

### 4.3 EXPIRED

Meaning: time-sensitive Memory whose active usefulness has elapsed.

Rules:

- excluded from normal Retriever input;
- retained temporarily for audit or consolidation;
- may be reactivated only through an explicit future policy, not by ordinary retrieval;
- may later transition to ARCHIVED.

### 4.4 ARCHIVED

Meaning: removed from active operational Memory but retained as historical storage.

Rules:

- excluded from ordinary Retrieval and AgentContext;
- receives `archived_at`;
- not reinforced or decayed by active lifecycle operations;
- can later be physically deleted under an explicit retention policy.

### 4.5 State transitions

```text
ACTIVE
  ├── conflicting replacement
  │       ↓
  │   SUPERSEDED
  │       ↓
  │    ARCHIVED
  │
  ├── expiration deadline reached
  │       ↓
  │     EXPIRED
  │       ↓
  │    ARCHIVED
  │
  └── capacity or explicit archive policy
          ↓
       ARCHIVED
```

Direct transitions from SUPERSEDED or EXPIRED back to ACTIVE are outside v0.1. A correction creates or selects a new ACTIVE record and preserves the historical state.

### 4.6 Transition invariants

- One user and `subject_key` should have at most one ACTIVE current-value Memory where the category is single-valued.
- SUPERSEDED requires a valid replacement identifier.
- EXPIRED should have an `expires_at` not later than transition time.
- ARCHIVED requires `archived_at`.
- State transitions replace immutable Memory snapshots; callers never mutate metadata in place.
- Lifecycle transitions do not change `created_at` and always advance `updated_at`.

## 5. Deduplication Strategy

### 5.1 Stage 1: exact match

Normalize content deterministically before comparison:

- Unicode normalization;
- surrounding whitespace removal;
- stable punctuation normalization;
- case folding for case-insensitive scripts;
- optional normalization of equivalent category-specific phrasing.

When user, type, normalized content, and relevant subject match:

- do not create a new Memory;
- reinforce the existing ACTIVE Memory;
- update reinforcement metadata and `updated_at`.

The raw user text may remain as stored content; the normalized fingerprint belongs in comparison logic or metadata.

### 5.2 Stage 2: subject-key match

For structured Profile and Preference Memory, `subject_key` is the primary deterministic grouping signal.

Examples:

```text
用户喜欢咖啡
preference:coffee

用户不喜欢咖啡
preference:coffee
```

The same subject does not imply duplication. The Lifecycle Service must compare normalized value and polarity:

- same subject + same value/polarity → duplicate and reinforce;
- same subject + changed value/polarity → conflict and supersede;
- multi-valued subject → type-specific append or merge policy.

### 5.3 Stage 3: deterministic lexical similarity

Without embeddings, v0.1 may use replaceable local heuristics:

- token overlap;
- Chinese n-gram overlap;
- normalized Jaccard similarity;
- known phrase aliases;
- category-specific parsers;
- common subject and compatible value extraction.

Lexical similarity alone must not silently supersede. Above a high threshold it may mark a duplicate candidate; ambiguous matches should remain separate or require a stronger structured subject signal.

### 5.4 Semantic similarity — Future

Semantic similarity is a later capability. It may eventually use a replaceable semantic detector, but this design does not authorize embeddings, a vector database, or RAG.

Before any semantic implementation, tests must define:

- false-positive tolerance;
- same-fact versus related-event behavior;
- contradiction detection;
- multilingual and paraphrase fixtures;
- user correction semantics.

## 6. Conflict Resolution

### 6.1 Selected policy: preserve history

Conflicts do not overwrite the old row and do not keep both records ACTIVE.

Example:

```text
Old ACTIVE:
  content = 用户喜欢咖啡
  subject_key = preference:coffee

New candidate:
  content = 用户不喜欢咖啡
  subject_key = preference:coffee
```

Resolution:

```text
create new Memory as ACTIVE
    ↓
transition old Memory to SUPERSEDED
    ↓
old.superseded_by = new.id
```

The new Memory enters normal Retrieval. The old Memory remains stored but is excluded.

### 6.2 Operation ordering

Without a multi-record Repository transaction in the current contract, Future implementation must avoid leaving two active conflicting records after partial failure.

Preferred mature operation:

```text
atomic repository transaction:
  save new ACTIVE
  update old SUPERSEDED + superseded_by
```

Metadata-first v0.1 should first define a service-level conflict result and tests. Production activation should follow only when the Repository can provide safe transition semantics or recovery reconciliation.

### 6.3 Type-specific conflict behavior

#### IDENTITY

Usually single-valued per `subject_key`, such as name or birthday. A confirmed new value supersedes the previous active value. No automatic time-based expiration.

#### PREFERENCE

Often mutable. Explicit corrections supersede the old preference. Repeated compatible statements reinforce it. Some preference subjects may be multi-valued and require a specific merge policy.

#### EXPERIENCE

Experiences are normally append-only events, not mutually exclusive current values. Similar events should deduplicate only when they refer to the same event identity or timestamp window.

#### RELATIONSHIP

Relationship Memory records milestones or shared events. It does not own current trust, familiarity, affection, or interaction count. Most milestones are append-only; corrected facts about the same milestone may supersede.

### 6.4 Ambiguous conflict

If subject or polarity cannot be determined confidently:

- do not supersede automatically;
- keep the new candidate separate only if Memory Policy accepts it;
- record diagnostic provenance where appropriate;
- allow future user correction or consolidation.

Preserving two uncertain records is safer than silently deleting or replacing a valid Memory.

## 7. Aging Strategy

### 7.1 General rules

Aging should be type-aware and run outside request-critical Agent reasoning.

It can adjust:

- effective importance;
- explicit expiration eligibility;
- archive priority;
- capacity eviction priority.

It must not rewrite Companion Identity, RelationshipState, or EmotionState.

### 7.2 IDENTITY / Profile Memory

Examples: user name, birthday, stable background.

Policy:

- no automatic expiration;
- no routine importance decay;
- reinforce explicit repeated confirmation;
- replace only through subject-key conflict resolution;
- archive only when superseded, explicitly deleted, or deemed invalid.

Identity here means user Profile Memory. It is not `CompanionProfile`, which remains the canonical answer to “Companion 是谁”.

### 7.3 PREFERENCE

Examples: music preference, communication style, likes and dislikes.

Policy:

- slow decay when not reinforced;
- explicit restatement refreshes recency and importance;
- direct contradiction supersedes;
- optional expiration for clearly temporary preferences;
- long-unused low-importance preferences become archive candidates.

Suggested design window: evaluate after 90 days without reinforcement, but do not automatically archive solely because the window elapsed.

### 7.4 EXPERIENCE / Event Memory

Examples: exam result, trip, project completion.

Policy:

- strongest recency decay;
- event-specific `expires_at` when active follow-up has a known horizon;
- high-importance milestone events may remain ACTIVE longer;
- repeated related events may later consolidate into a summary;
- ordinary expired events transition to EXPIRED and then ARCHIVED.

Suggested design windows:

- ordinary event review: 30 days;
- important event review: 180 days;
- explicit milestone: no automatic expiration unless policy says otherwise.

### 7.5 RELATIONSHIP Memory

Examples: first meeting, important promise, shared milestone.

Policy:

- slow or no automatic decay for major milestones;
- ordinary low-value interaction events should not be stored as Memory;
- repeated related milestones may consolidate;
- archive only after supersession, explicit correction, or capacity review.

Relationship Memory records what happened. `RelationshipState` owns how the relationship currently measures and changes.

### 7.6 Aging execution

Future lifecycle maintenance should run through one explicit application boundary:

- scheduled maintenance;
- startup maintenance with bounded work;
- explicit administrative operation;
- opportunistic bounded batch outside LLM latency.

It should not run once per `ContextAssembler.assemble()` or once per Agent tool-loop step.

## 8. Capacity Management

### 8.1 Capacity principles

Capacity should be scoped by `user_id` and semantic category. A single global row count would allow event-heavy users to displace stable Profile facts.

Capacity is an active-context budget, not necessarily a physical deletion limit. Exceeding it should generally archive or consolidate before deleting.

### 8.2 Proposed configurable defaults

These are Future starting values, not current constants:

| Category | Suggested active capacity per user | Primary overflow action |
| --- | ---: | --- |
| Profile / IDENTITY | 64 | supersede by subject; archive invalid duplicates |
| Preference | 128 | supersede, merge, then archive lowest-value stale records |
| Experience | 256 | expire, consolidate, then archive oldest low-value events |
| Relationship Memory | 128 | consolidate related milestones; archive low-value duplicates |

The values must be configurable and validated against product usage before becoming defaults.

### 8.3 Overflow priority

When a category exceeds capacity:

1. remove SUPERSEDED and EXPIRED records from the active set;
2. archive exact or high-confidence duplicates;
3. consolidate repeated low-value EXPERIENCE records;
4. rank remaining ACTIVE records using importance, reinforcement, recency, and type policy;
5. archive the lowest-value eligible records;
6. never automatically evict protected user instructions or explicitly pinned Memory without a dedicated policy.

### 8.4 Physical deletion

ARCHIVED does not mean deleted. Future deletion requires a separate retention policy considering:

- user deletion requests;
- privacy and regulatory requirements;
- archive age;
- provenance/audit needs;
- whether a supersession chain still references the record.

### 8.5 Capacity observability

Future diagnostics should expose counts only, without logging Memory content:

- ACTIVE count by type;
- SUPERSEDED, EXPIRED, and ARCHIVED counts;
- transitions per maintenance run;
- capacity overflow events;
- unresolved conflict count;
- deduplication and consolidation counts.

## 9. Integration Boundary

### 9.1 Lifecycle Service

Owns Memory maintenance:

- validate and apply state transitions;
- reinforce and decay;
- detect or consume deduplication/conflict results;
- set supersession, expiration, and archive metadata;
- enforce type-specific aging and capacity policy;
- persist replacement snapshots through MemoryService/Repository.

It does not construct AgentContext, format prompts, or select query-relevant Memory.

### 9.2 Retriever

Owns selection and ranking:

- consume only eligible ACTIVE Memory;
- rank by query relevance, importance, recency, and type weight;
- enforce retrieval limit;
- remain read-only.

It does not change lifecycle state, archive records, persist reinforcement, or resolve conflicts.

Filtering responsibility should initially live in the Provider or a lifecycle-aware query boundary before `MemoryRetriever.retrieve()`. The pure Retriever should not gain Repository access.

### 9.3 AgentMemoryProvider

Owns adaptation:

- load the user's Memory through MemoryService;
- exclude non-ACTIVE Memory under Future lifecycle semantics;
- invoke MemoryRetriever;
- convert entities to Agent-facing strings.

It does not mutate lifecycle state.

### 9.4 ContextAssembler

Owns context composition:

- pass the user and current query to MemoryProvider;
- receive formatted selected Memory;
- assign it to `AgentContext.memories`.

It does not access MemoryRepository, parse lifecycle metadata, rank Memory, or persist transitions.

### 9.5 Prompt Formatter

Owns presentation only. It renders the selected `AgentContext.memories` values. It must not query or maintain Memory.

### 9.6 Target flow

```text
Memory Creation
    ↓
Memory Policy
    ↓
MemoryService / Repository
    ↓
Lifecycle Management
    ├── deduplicate
    ├── supersede conflicts
    ├── expire
    ├── archive
    └── enforce capacity
          ↓
ACTIVE Memory view
          ↓
AgentMemoryProvider
          ↓
MemoryRetriever
          ↓
ContextAssembler
          ↓
AgentContext
          ↓
Prompt Formatter
```

## 10. Future Migration Plan

### Phase 1: Lifecycle vocabulary and compatibility readers

- Define a lifecycle state enum or equivalent internal value object.
- Define validated metadata accessors.
- Treat missing `lifecycle_state` as ACTIVE.
- Add unit tests without changing SQLite columns.

Status: Future.

### Phase 2: Exact deduplication and subject keys

- Add deterministic normalization and fingerprints.
- Generate `subject_key` for supported structured types.
- Replace current equality/suffix logic behind a dedicated deduplication policy.
- Keep ambiguous candidates independent.

Status: Future.

### Phase 3: Supersession transactions

- Define conflict decision objects separate from Memory Policy.
- Implement history-preserving ACTIVE → SUPERSEDED transitions.
- Add `superseded_by` validation.
- Establish atomic or recoverable Repository semantics before production activation.

Status: Future.

### Phase 4: Lifecycle-aware retrieval

- Filter non-ACTIVE records before MemoryRetriever.
- Preserve Retriever as a pure ranking component.
- Add tests proving old conflicting, expired, and archived records never enter AgentContext.

Status: Future.

### Phase 5: Type-aware aging

- Add a bounded maintenance operation.
- Apply different IDENTITY, PREFERENCE, EXPERIENCE, and RELATIONSHIP rules.
- Set and evaluate `expires_at` only for eligible Memory.
- Transition EXPIRED records without physical deletion.

Status: Future.

### Phase 6: Capacity governance

- Add per-user/type counts and configurable limits.
- Archive or consolidate overflow according to category rules.
- Add content-free lifecycle diagnostics.

Status: Future.

### Phase 7: Promote lifecycle data to schema

After metadata semantics are stable and measured, consider dedicated columns or a lifecycle table for:

- indexed state filtering;
- `subject_key` uniqueness among ACTIVE records;
- expiration scans;
- supersession integrity;
- bulk maintenance performance.

This phase requires an explicit database migration design and is not part of v0.1.

### Phase 8: Retire metadata compatibility

- Backfill lifecycle columns/table from validated metadata.
- Retain compatibility reads during migration.
- remove duplicate metadata fields only after all repositories and tests use the formal schema.

Status: Future.

## 11. Design Constraints and Non-goals

The v0.1 architecture explicitly excludes:

- source-code implementation in this documentation task;
- changes to the current Memory or SQLite schema;
- vector databases;
- embeddings;
- RAG;
- semantic similarity implementation;
- automatic destructive deletion;
- lifecycle work inside ContextAssembler;
- prompt changes;
- treating Companion Identity, RelationshipState, or EmotionState as generic Memory;
- using archived history as normal Agent context.
