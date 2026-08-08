# Companion Agent Context Architecture

## Document Status

- Scope: Companion Backend Agent Context analysis
- Basis: current repository code under `backend/`
- Current architecture: implemented behavior observed in code
- Future architecture: design proposal only; not implemented

This document describes how the current Backend assembles the information required by the Agent Runtime and proposes an independent `ContextAssembler` as the future assembly boundary. It does not change `AgentContext`, prompt construction, Memory, or any runtime behavior.

## 1. Current Architecture

### 1.1 AgentContext

The runtime context model is `app.core.agent.context.AgentContext`. It is a frozen, keyword-only dataclass and currently contains:

| Field | Meaning | Current source |
| --- | --- | --- |
| `user_id` | Current user identifier | `AgentState` |
| `conversation_id` | Current conversation identifier | `AgentState` |
| `message` | Current user message | `AgentState` |
| `memories` | Retrieved long-term user memory strings | Memory Provider |
| `personality` | Companion identity and personality view | `PersonalityContextBuilder` |
| `relationship` | User-scoped relationship snapshot | Relationship Provider and context builder |
| `emotion` | Companion emotion toward the current user | Emotion Provider, Policy, and context builder |
| `emotion_state` | Detected current user emotion | `AgentState` |
| `conversation_history` | Recent persisted conversation messages | Conversation Provider |
| `avatar_state` | Current or candidate Avatar state | Avatar runtime boundary |
| `voice_context` | Current voice expression context | Voice runtime boundary |
| `knowledge_context` | Retrieved knowledge chunks | Knowledge Retriever |
| `tasks` | Current user tasks | Task Service |
| `tools` | Tools available to the Agent | Tool definition source |
| `observations` | Results from previous tool calls in the Agent loop | `AgentState.tool_results` |

The only current production assembly point that constructs this complete `AgentContext` is `ConversationOrchestrator.reason()` in `app.core.orchestrator.orchestrator`.

`AgentController` does not retrieve business context. It creates an `AgentState`, binds tool execution state, runs the Agent loop, and requires a final response. This separation should be preserved.

### 1.2 Companion Identity

`CompanionProfile` is the canonical persisted Companion identity source. The current chat path loads the profile before Agent execution and binds it to a request-scoped `CompanionExecutionContext`.

The current path is:

```text
ChatService
    ↓ load CompanionProfile
CompanionExecutionContext
    ↓ request-scoped profile snapshot
ConversationOrchestrator.reason()
    ↓
PersonalityContextBuilder
    ↓
PersonalityContext
```

`IdentityResolver` and `ResolvedIdentity` already exist as a runtime identity resolution abstraction. However, they are not connected to the current ChatService-to-Orchestrator chat path. The active path still passes the `CompanionProfile` through `CompanionExecutionContext` and builds `PersonalityContext` inside the Orchestrator.

This distinction is important:

- Current: `CompanionExecutionContext` supplies `CompanionProfile` to the Orchestrator.
- Available but not integrated: `IdentityResolver.resolve(companion_id)` produces `ResolvedIdentity`.
- Future: `ContextAssembler` should consume `IdentityResolver` instead of creating a second identity source.

### 1.3 Personality

`PersonalityContextBuilder` converts the canonical `CompanionProfile` into the immutable `PersonalityContext` consumed by `AgentContext`.

The context includes:

- Companion name, identity, and description
- traits
- speaking style
- behavior rules
- preferences
- optional `voice_reference`
- optional `avatar_reference`

The Orchestrator first uses the request-scoped `CompanionProfile`. Its personality helper also supports a configured Personality Provider and a legacy adapter path for compatibility. Retrieval and conversion failures are logged and return `None`, allowing the conversation to continue.

The old `PersonalityProfile` is therefore a compatibility input, not an additional canonical runtime personality source.

### 1.4 Memory

Memory is loaded through the independent Memory Provider contract. In the main Agent path, `ConversationOrchestrator.reason()`:

1. invokes Memory Intelligence processing for the current message;
2. asks the Memory Provider for the user's stored memory collection;
3. places the returned strings in `AgentContext.memories`.

The concrete provider adapts `MemoryService` and keeps the Orchestrator independent of SQLite or another repository implementation.

Memory represents long-term user facts and experiences. It is not part of the static Companion identity.

### 1.5 Relationship

Relationship state is loaded through `RelationshipProvider`, which reads the user-scoped persisted `RelationshipState` from `RelationshipRepository`.

The current Orchestrator flow is:

```text
user_id
    ↓
RelationshipProvider.get_relationship()
    ↓
RelationshipState
    ↓
RelationshipContextBuilder
    ↓
AgentContext.relationship
```

The resulting `RelationshipContext` contains familiarity, trust, affection, interaction count, and the last interaction timestamp. Missing state produces no relationship context. Retrieval or conversion failures are logged and handled fail-open.

Relationship represents the evolving state between the Companion and a user. It is not Identity and is not stored as ordinary Memory.

### 1.6 Emotion

The Backend has two separate emotion concepts in `AgentContext`:

- `emotion`: the Companion's current emotion toward the user, represented by `app.modules.emotion.EmotionContext`;
- `emotion_state`: detected current user emotion, represented by `app.core.emotion.EmotionState`.

Companion Emotion follows a request-level Candidate model:

```text
Persisted Companion EmotionState for user_id
    ↓
EmotionPolicy evaluates current user message
    ↓
Candidate Companion EmotionState
    ↓
EmotionContextBuilder
    ↓
AgentContext.emotion
```

The Candidate exists only inside the current request's `EmotionExecutionContext`. It can influence the current LLM call, but the Orchestrator does not persist it.

Persistence occurs later in `ChatService`, only after the final Assistant reply is generated and the Assistant message is saved successfully. Commit failures are fail-open and do not turn a successful text chat into a failed request. Agent, LLM, request, or Assistant-message persistence failures do not commit the Candidate.

### 1.7 Conversation Runtime

Recent conversation history is loaded through the configured Conversation Provider. The Orchestrator requests up to ten recent messages for the same user and conversation, excluding the current message identifier when provided.

The result becomes `AgentContext.conversation_history`. This is the current conversation window, not long-term Memory.

If no Conversation Provider is configured, the context uses an empty history. Unlike Personality, Relationship, and Emotion helpers, the current history retrieval expression does not add a local catch-and-fail-open wrapper inside `ConversationOrchestrator.reason()`.

### 1.8 Prompt Construction

The main fallback LLM path calls `build_prompt_context(context)`. `AgentBrain` also delegates prompt construction to the same formatter before calling the LLM Provider. This makes `build_prompt_context()` the shared current prompt formatter for Agent context.

It renders sections in this stable order:

1. Personality
2. Relationship, when present
3. Companion Emotion
4. Current User Emotion, when present
5. User Memory
6. Recent Conversation, when present
7. Relevant Knowledge, when present
8. Current Tasks
9. Available Tools
10. Tool Observations
11. Current User message
12. User and Conversation identifiers
13. final-answer or tool-call output instruction

`VoiceReference` and `AvatarReference` are already copied from `CompanionProfile` into `PersonalityContext`. The current prompt formatter does not render either reference. They therefore exist in the runtime personality view but do not currently influence the LLM prompt.

## 2. Current Runtime Flow

The primary current Chat and Agent flow is:

```text
Chat request
    ↓
ChatService saves User message
    ↓
ChatService loads CompanionProfile
    ↓
ChatService binds request-scoped execution contexts
    ├── CompanionExecutionContext
    ├── EmotionExecutionContext
    ├── Avatar execution context
    └── Voice execution context
    ↓
AgentController creates AgentState
    ↓
ConversationOrchestrator.reason()
    ├── Memory Provider
    ├── Relationship Provider + Context Builder
    ├── CompanionExecutionContext + PersonalityContextBuilder
    ├── Emotion Provider + Policy + Context Builder
    ├── Conversation Provider
    ├── Avatar / Voice runtime context
    ├── Tasks, Tools, Knowledge, and Tool Observations
    └── constructs AgentContext
    ↓
build_prompt_context()
    ↓
LLM Provider
    ↓
Agent decision / final Assistant reply
    ↓
ChatService saves Assistant message
    ↓
ChatService commits eligible Candidate state
```

The current boundaries are:

| Context category | Meaning | Lifetime |
| --- | --- | --- |
| Identity | Static definition of the Companion | Persisted profile; request snapshot |
| Memory | Long-term user facts, preferences, and experiences | Persisted, user-scoped |
| Relationship | Evolving relationship between user and Companion | Persisted, user-scoped |
| Companion Emotion | Current Companion state toward one user | Persisted baseline plus request Candidate |
| Conversation | Current conversation history and message | Conversation-scoped |

## 3. Current Problems

### 3.1 ConversationOrchestrator has accumulated assembly responsibilities

`ConversationOrchestrator.reason()` currently retrieves or calculates nearly every context category, converts domain state into context models, constructs `AgentContext`, and then invokes the Agent Brain or LLM. This works, but it combines orchestration with context assembly and increases the class's dependency surface.

Adding more context domains directly to the Orchestrator would continue this growth and make assembly behavior harder to test independently.

### 3.2 Identity resolution has two runtime paths at different maturity levels

`IdentityResolver` is implemented, while the active chat path still uses `CompanionExecutionContext.profile` followed by `PersonalityContextBuilder`. These do not currently produce conflicting state because both ultimately derive from `CompanionProfile`, but the newer resolver is not yet the active runtime entry point.

Future integration must replace the current lookup path rather than merge two identity results.

### 3.3 Fail-open behavior is distributed

Personality, Relationship, Companion Emotion, Avatar, and Voice use local optional/fail-open behavior in different helper methods or request boundaries. Conversation history, Memory, Knowledge, Tasks, and Tools have different failure behavior.

The system does not currently expose one assembly policy that documents which context is required, which is optional, and how partial context is reported.

### 3.4 Context retrieval and formatting are coupled through implicit field expectations

The formatter expects a fully constructed `AgentContext`, but the rules determining empty versus absent sections are spread between the Orchestrator and formatter. For example, missing Personality and Emotion become empty sections, while missing Relationship and Conversation sections are omitted.

### 3.5 Capability references are present but unused by prompt generation

`voice_reference` and `avatar_reference` are available through `PersonalityContext`, but `build_prompt_context()` does not output them. This is not a defect in the current text-generation flow; these are capability references rather than natural-language personality instructions. Their current presence should not be interpreted as active LLM influence.

## 4. Future ContextAssembler Design

> **Future / Planned:** No `ContextAssembler` described in this section exists in the current codebase.

### 4.1 Recommended architecture

Introduce an independent application-layer `ContextAssembler` that owns context retrieval and conversion, while preserving the existing domain Providers, Candidate transaction boundaries, `AgentContext`, and prompt formatter.

```text
ContextAssemblyRequest
    ├── companion_id
    ├── user_id
    ├── conversation_id
    ├── current message
    └── current message id
          ↓
ContextAssembler
    ├── IdentityResolver
    ├── MemoryProvider
    ├── RelationshipProvider
    ├── EmotionProvider + EmotionPolicy
    ├── ConversationProvider
    └── existing optional context sources
          ↓
AgentContext
          ↓
Prompt Formatter / AgentBrain
          ↓
LLM
```

The core requested flow is:

```text
IdentityResolver
MemoryProvider
RelationshipProvider
EmotionProvider
Conversation Context
    ↓
ContextAssembler
    ↓
AgentContext
    ↓
build_prompt_context()
    ↓
LLM
```

### 4.2 ContextAssembler responsibilities

The future assembler should:

- resolve the canonical Companion identity through `IdentityResolver`;
- derive `PersonalityContext` from the resolved identity without copying or merging a second personality source;
- retrieve user-scoped long-term Memory;
- retrieve and convert user-scoped Relationship state;
- evaluate the request-scoped Companion Emotion Candidate and convert it to `EmotionContext`;
- retrieve recent Conversation history;
- collect existing orthogonal inputs such as tools, observations, tasks, knowledge, Avatar state, Voice context, and detected user emotion;
- return one complete `AgentContext` snapshot;
- apply an explicit required-versus-optional context policy;
- avoid prompt formatting and LLM invocation.

The assembler must not persist Candidate Emotion or Avatar state. Candidate commits remain at the existing ChatService success boundary.

### 4.3 Responsibility boundaries

#### ConversationOrchestrator

Responsible for:

- coordinating the Agent reasoning flow;
- asking the assembler for an `AgentContext`;
- delegating that context to `AgentBrain` or the LLM decision path;
- coordinating tool-loop decisions.

Not responsible for individual repository or Provider retrieval details.

#### ContextAssembler

Responsible for:

- retrieving context through established interfaces;
- converting domain snapshots into Agent-consumable context models;
- assembling one request-level `AgentContext`;
- enforcing documented optional and fail-open rules.

Not responsible for final prompt text, LLM calls, message persistence, or Candidate commits.

#### Prompt Formatter

Responsible only for:

- deterministic conversion of `AgentContext` into the LLM prompt representation;
- section ordering and presentation.

It must not read repositories, call Providers, or mutate runtime state.

#### AgentController

Responsible for:

- creating and running generic Agent execution state;
- managing the Agent loop and tool execution context;
- returning a final Agent response.

It must not directly depend on Identity, Memory, Relationship, Emotion, or Conversation repositories and Providers.

### 4.4 Required and optional context policy

A future assembly contract should make the following distinction explicit:

| Context | Recommended policy | Reason |
| --- | --- | --- |
| Request identifiers and current message | Required | Agent execution cannot be scoped without them |
| Canonical Companion Identity | Required | Prevents running with an ambiguous or second personality source |
| PersonalityContext derived from Identity | Required after identity resolution | Represents the Companion's stable identity |
| Memory | Optional / fail-open | Retrieval failure should not prevent basic conversation |
| Relationship | Optional / fail-open | Existing behavior already permits absence |
| Companion Emotion | Optional / fail-open | Existing Candidate evaluation is fail-open |
| Conversation history | Optional / fail-open | Current message can still be answered without history |
| Tools, Tasks, Knowledge, Avatar, Voice | Optional according to configured capability | These are orthogonal runtime capabilities |

This is a Future policy recommendation, not a statement that the current code handles every listed dependency this way.

### 4.5 State and transaction rules

The assembler should produce a request snapshot, not a new persistent source.

- `CompanionProfile` remains the canonical Identity source.
- `ResolvedIdentity` remains a derived runtime view.
- Memory, Relationship, and Emotion retain their own repositories and ownership.
- Emotion Candidate state remains request-scoped.
- Conversation history remains conversation-scoped.
- ChatService remains the final transaction boundary for Assistant message persistence and subsequent Candidate commits.
- Assembly failure must never partially persist Emotion or Avatar Candidate state.

## 5. Migration Strategy

### Phase 1: Document and test the current assembly contract

- Preserve `ConversationOrchestrator.reason()` behavior.
- Record current field sources, prompt ordering, and failure semantics.
- Add characterization tests before moving responsibilities.

Status: documentation is provided here; implementation work is Future.

### Phase 2: Introduce ContextAssemblyRequest and ContextAssembler

- Add a request model containing only identifiers and current request inputs.
- Move retrieval and context-builder calls from `ConversationOrchestrator.reason()` into the assembler.
- Keep the existing `AgentContext` type unchanged.
- Keep `build_prompt_context()` unchanged.

Status: Future.

### Phase 3: Activate IdentityResolver as the identity entry point

- Resolve the current `CompanionProfile` through `IdentityResolver` inside the assembler.
- Derive Personality from that resolved identity.
- Retire the active Orchestrator fallback that can independently retrieve legacy personality, while retaining adapters only at controlled compatibility boundaries.
- Do not merge `ResolvedIdentity` with a separately retrieved personality source.

Status: Future.

### Phase 4: Centralize assembly policy and observability

- Define required and optional context dependencies.
- Add structured diagnostics for omitted optional context without leaking user content.
- Verify fail-open behavior for Memory, Relationship, Emotion, and Conversation independently.

Status: Future.

### Phase 5: Remove obsolete Orchestrator assembly helpers

- Remove helpers only after all call paths use `ContextAssembler` and characterization tests pass.
- Keep AgentController, Prompt Formatter, and persistence boundaries independent.

Status: Future.

## 6. Next Recommendation

The next implementation step should be a narrow Context Assembly foundation rather than adding another Provider directly to `ConversationOrchestrator`.

Recommended sequence:

1. Add characterization tests for the current `AgentContext` field sources and prompt section order.
2. Define a request-level `ContextAssemblyRequest` and an assembler interface.
3. Implement `ContextAssembler` using the existing Providers and builders.
4. Integrate `IdentityResolver` as the sole identity resolution path inside the assembler.
5. Switch `ConversationOrchestrator.reason()` to request an assembled context.
6. Confirm that ChatService still owns Assistant-message persistence and Candidate commits.

Do not change the prompt format, Memory storage, `AgentContext`, Chat API, or Candidate commit semantics as part of the initial extraction. The first migration should be behavior-preserving and should reduce Orchestrator responsibilities without introducing a second context or identity source.
