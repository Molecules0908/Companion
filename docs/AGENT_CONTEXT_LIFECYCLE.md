# Companion AgentContext Lifecycle

## Document Status

- Scope: Backend request and Agent context lifecycle
- Basis: current code under `backend/`
- Current Production: behavior wired by the current runtime composition root
- Current Optional Path: implemented but only active when explicitly injected
- Future Target: design proposal, not implemented

This document describes how context lives during one Companion chat request after the introduction of `ContextAssembler` v0.1. It deliberately distinguishes the default production path from the optional assembler path. It does not imply that the Future design is already active.

## 1. Current Lifecycle

### 1.1 Important lifecycle scopes

One HTTP chat request and one `AgentContext` are not necessarily the same lifetime.

`ChatService.chat()` establishes the request boundary. Inside that request, `AgentController` creates one mutable `AgentState`, and `AgentLoop` may call `ConversationOrchestrator.reason()` multiple times when tools are used. A fresh immutable `AgentContext` is assembled for every reasoning step. Tool results accumulate in the shared `AgentState` and are copied into each subsequent context.

The main scopes are therefore:

```text
Chat request
    ├── one request-scoped CompanionExecutionContext
    ├── one request-scoped EmotionExecutionContext
    ├── one request-scoped Avatar execution context
    ├── one request-scoped VoiceExecutionContext
    ├── one AgentState
    └── one or more reasoning steps
            └── one new AgentContext per step
```

`AgentContext` is a frozen snapshot. It is consumed for one Agent decision and is not the persistent owner of Identity, Memory, Relationship, Emotion, Conversation, Avatar, or Voice state.

### 1.2 Request entry

For a chat request, `ChatService.chat()` currently performs these operations:

1. chooses or creates a `conversation_id`;
2. persists the current User message;
3. binds request-scoped Avatar lifecycle, Emotion, and Voice execution contexts;
4. detects the current user's emotion, when configured;
5. extracts and persists candidate Memory through the configured legacy extraction path, when configured;
6. loads the canonical `CompanionProfile` through `CompanionService`;
7. binds that profile in `CompanionExecutionContext`;
8. binds the request Avatar state;
9. invokes `AgentController.run()`.

`AgentController` creates an `AgentState` containing the current identifiers, message, current message identifier, and detected user emotion. It also binds the tool execution context for the Agent run.

### 1.3 Current Production path

The current production composition root is `backend/app/core/runtime/builder.py`. It constructs `ConversationOrchestrator` without creating or injecting a `ContextAssembler`.

Consequently, the default production path is still:

```text
User Input
    ↓
ChatService
    ↓
AgentController
    ↓
AgentLoop
    ↓
ConversationOrchestrator.reason()
    ├── Memory retrieval
    ├── Personality construction
    ├── Relationship retrieval
    ├── Emotion Candidate evaluation
    ├── Avatar and Voice context evaluation
    ├── Conversation history retrieval
    ├── Tasks, Tools, Knowledge, Observations
    └── constructs AgentContext directly
    ↓
AgentBrain or build_prompt_context()
    ↓
LLM
    ↓
Agent decision
```

In this path, `ConversationOrchestrator.reason()` remains the direct `AgentContext` assembly point.

If the LLM returns a tool call, `AgentLoop` executes the tool, appends its `ToolResult` to `AgentState`, and calls `reason()` again. The Orchestrator then builds another `AgentContext` containing the updated observations.

### 1.4 Current Optional ContextAssembler path

`ContextAssembler` v0.1 exists in `backend/app/modules/context/assembler.py`. `ConversationOrchestrator` accepts an optional `context_assembler` constructor argument.

When a caller explicitly supplies it, the reasoning path becomes:

```text
ConversationOrchestrator.reason()
    ├── retains flow-level coordination
    ├── supplies Profile and orthogonal capability inputs
    ↓
ContextAssembler.assemble()
    ├── MemoryProvider
    ├── PersonalityContextBuilder
    ├── RelationshipProvider + Builder
    ├── EmotionProvider + Policy + Builder
    ├── ConversationProvider
    ├── Avatar / Voice factories after Emotion evaluation
    └── constructs AgentContext
    ↓
AgentBrain or build_prompt_context()
    ↓
LLM
```

The assembler does not own any data and does not persist Candidate state. It reads through existing Providers, invokes existing context builders and policies, and returns the existing `AgentContext` type.

This path is implemented and tested, but it is not the default production path because the runtime builder does not inject it.

### 1.5 Response and request completion

When the Agent loop produces a final response:

1. `AgentController` returns the final response to `ChatService`;
2. `ChatService` changes the Avatar lifecycle to speaking;
3. `ChatService` persists the Assistant message;
4. only after that save succeeds, it records the Relationship interaction;
5. it commits the request's Companion Emotion Candidate;
6. it commits the request's Avatar Candidate;
7. it captures the request Voice context for the response;
8. its `finally` block returns the lifecycle to idle and resets every request-scoped execution context.

Relationship, Emotion, and Avatar update failures are logged and handled fail-open after the Assistant message has been saved. They do not replace a successful text response with a chat failure.

If Agent execution or Assistant-message persistence fails, the later Relationship, Emotion, and Avatar update calls are not reached. Request-scoped contexts are still reset by the `finally` block.

## 2. Context Classification

### 2.1 Static Identity

#### CompanionProfile

`CompanionProfile` is the canonical persisted Companion identity snapshot. `ChatService` loads it once for the request and stores it in `CompanionExecutionContext`.

It contains the Companion's stable profile and personality definition, behavior rules, preferences, and optional capability references. It is static relative to a single request, although it can be changed by explicit identity-management operations outside the Agent context lifecycle.

#### PersonalityContext

`PersonalityContextBuilder` derives `PersonalityContext` from `CompanionProfile`. This is a runtime view, not a second identity source.

Under both assembly paths, Personality can be rebuilt for each reasoning step. The source Profile remains the same request-scoped snapshot.

### 2.2 Long-lived State

#### Memory

Memory stores durable user facts, preferences, instructions, experiences, and related long-term information. It is persisted independently of `AgentContext` and retrieved by user identifier.

Each reasoning step retrieves Memory through the independent Memory Provider. The returned strings are copied into `AgentContext.memories`.

#### Relationship

Relationship stores the long-lived relationship state for a user, including familiarity, trust, affection, interaction count, and last interaction time.

Each reasoning step reads the persisted snapshot through `RelationshipProvider` and converts it into `RelationshipContext`. After a successful Assistant-message save, `ChatService` records the completed interaction through `RelationshipService`.

### 2.3 Request State

#### User Input and identifiers

The current `user_id`, `conversation_id`, message, current message identifier, and detected user emotion are held by `AgentState`. They are copied into each `AgentContext` produced during that Agent loop.

#### Conversation

Recent messages are persisted conversation records, but their use as a context window is request- and reasoning-step-specific. The Conversation Provider retrieves up to ten recent messages, excluding the current message identifier when present.

#### Emotion Candidate

The Companion Emotion Candidate is generated for the current request from:

```text
Persisted Companion EmotionState for user_id
    + current user message
    ↓
EmotionPolicy
    ↓
Candidate EmotionState
```

The Candidate is stored only in the request-scoped `EmotionExecutionContext`. Once present, subsequent Agent reasoning steps reuse it rather than evaluating and replacing it again.

The Candidate is converted into `EmotionContext` and can influence the current `AgentContext` and prompt. It is not persistent merely because it was used by the LLM.

### 2.4 Capability Reference

#### VoiceReference

`VoiceReference` is an optional lightweight reference stored on `CompanionProfile` and copied into `PersonalityContext`. It identifies a Voice capability but does not contain audio assets or model resources.

#### AvatarReference

`AvatarReference` is an optional lightweight Avatar identifier stored on `CompanionProfile` and copied into `PersonalityContext`. It does not own Avatar runtime state or renderer assets.

Both references are present in the runtime Personality view. The current `build_prompt_context()` formatter does not render them, so they do not currently alter the LLM prompt.

## 3. Persistence Boundary

### 3.1 Database-backed reads

The concrete runtime builder currently configures SQLite-backed implementations for several domains. The following context sources may read persisted state through their service or repository boundaries:

| Source | Persistent owner | Context behavior |
| --- | --- | --- |
| `CompanionProfile` | Companion Store | Loaded by `ChatService`, then bound for the request |
| Memory | Memory Repository | Retrieved through Memory Provider on each reasoning step |
| Relationship | Relationship Repository | Retrieved through Relationship Provider on each reasoning step |
| Companion Emotion | Emotion Repository | Baseline read before Candidate evaluation |
| Conversation | Conversation Store | Recent messages read for each reasoning step |
| Avatar state | Avatar Repository | Baseline read when deriving a request Candidate |
| Voice Profile | Voice Repository | Read when creating Voice context |
| Tasks | Task Store | Current tasks read by the Orchestrator |

`AgentContext` itself is never persisted as a unit.

### 3.2 Request-only values

The following exist only for the active execution unless another domain explicitly persists them:

- `AgentState` and its current step/tool observations;
- each immutable `AgentContext` snapshot;
- `PersonalityContext` derived from the request Profile;
- `RelationshipContext` derived from persisted state;
- `EmotionContext` derived from the Candidate;
- the Companion Emotion Candidate before commit;
- Avatar and Voice request contexts;
- retrieved Memory and Conversation lists copied into the context;
- formatted prompt text.

### 3.3 Emotion Candidate lifecycle

The exact Companion Emotion lifecycle is:

```text
ChatService binds EmotionExecutionContext(user_id)
    ↓
reasoning step reads persisted EmotionState
    ↓
EmotionPolicy evaluates current message
    ↓
Candidate saved in request ContextVar
    ↓
EmotionContext enters AgentContext
    ↓
LLM / Agent loop uses Candidate context
    ↓
final Assistant reply generated
    ↓
Assistant message saved successfully
    ↓
ChatService.commit_candidate()
    ↓
Emotion Repository persistence
    ↓
request ContextVar reset
```

If the Agent, LLM, request, or Assistant-message save fails, the commit step is not reached. If Emotion persistence itself fails, the error is logged and the successful chat response remains valid.

### 3.4 Memory write boundary

Memory currently has two write-related paths, and neither uses the Emotion Candidate commit boundary.

#### ChatService extraction path

After persisting the User message and before loading `CompanionProfile` or invoking the Agent, `ChatService` optionally extracts memory candidates from the current message and immediately calls `MemoryService.create_memory()` for each candidate.

Extraction errors are logged and ignored. The individual `create_memory()` calls occur outside that extraction `try` block, so a persistence error from those calls is not locally converted to fail-open by `_extract_and_persist_memories()`.

These writes can therefore occur before an Assistant response exists. They are not rolled back if the LLM later fails.

#### Memory Intelligence path

At the beginning of every `ConversationOrchestrator.reason()` call, `_process_memory_intelligence()` may extract, evaluate, reinforce, or persist Memory. The Orchestrator catches and logs failures from the Memory Intelligence service.

Because `AgentLoop` may invoke `reason()` more than once, this processing may be called multiple times within one chat request. Deduplication and reinforcement behavior belongs to the Memory Intelligence implementation, not to `AgentContext`.

After processing, Memory is retrieved for context assembly. Memory persistence is therefore independent from the successful Assistant-message transaction boundary used by Companion Emotion and Avatar Candidate commits.

## 4. Current Problems

### 4.1 The production composition root does not enable ContextAssembler

`backend/app/core/runtime/builder.py` constructs `ConversationOrchestrator` without a `ContextAssembler`. The new module is consequently not active in the default production runtime.

### 4.2 Orchestrator still owns the old assembly logic

The fallback branch in `ConversationOrchestrator.reason()` still retrieves Memory, Personality, Relationship, Emotion, Conversation, and other context fields before constructing `AgentContext` directly.

### 4.3 Two assembly paths coexist

The optional `ContextAssembler` path and the legacy Orchestrator path implement parallel assembly behavior. Tests cover the new module and optional delegation, but every future context change must currently consider both paths until migration completes.

### 4.4 AgentContext lifetime is easy to mistake for request lifetime

An Agent request can produce multiple `AgentContext` instances because tool calls cause repeated reasoning steps. Any future cache or Candidate policy that assumes exactly one assembly per chat request could produce repeated work or inconsistent state.

### 4.5 Persistence boundaries are not uniform

Companion Emotion and Avatar use success-gated Candidate commits. Relationship is updated after Assistant-message persistence. Memory may be written before Agent execution and again during each reasoning step. These are intentional current differences, but they require explicit documentation and must not be hidden behind a generic “state commit” label.

## 5. Cache Strategy — Future

> **Future / Planned:** No new caching system is implemented by ContextAssembler v0.1.

### 5.1 Reasonable cache candidates

#### Companion Identity

`CompanionProfile` is a good cache candidate because it is stable during a request and changes less frequently than conversational state. A future cache should be keyed by `companion_id` and use explicit invalidation or a profile version/update timestamp.

The request should continue to use one immutable Profile snapshot even if the backing identity changes concurrently.

#### PersonalityContext

`PersonalityContext` is deterministically derived from `CompanionProfile`. It can be cached together with the Profile or keyed by the identity version. It must not be cached independently without a way to invalidate it when traits, style, behavior rules, preferences, Voice reference, or Avatar reference change.

Capability references can benefit from the same identity cache because they are part of the Profile snapshot. Caching the referenced Voice or Avatar resources is a separate capability-domain concern.

### 5.2 Values that cannot use a simple shared cache

#### Memory

Memory can change during the same chat request through ChatService extraction and Memory Intelligence. Retrieval is also user- and query-dependent in parts of the Memory contract. A process-wide value cache risks stale facts and missed reinforcement updates.

A future request-local snapshot could avoid repeated identical reads within one Agent loop, but only after defining whether tool actions or Memory Intelligence can modify Memory between reasoning steps.

#### Companion Emotion

Emotion combines a persisted baseline with a request-specific Candidate. A global cache of the effective Emotion could leak Candidate state across requests or users.

The request-scoped `EmotionExecutionContext` already acts as the appropriate short-lived reuse mechanism: once a Candidate exists, subsequent reasoning steps reuse it. Persisted baseline caching would still require concurrency and version checks.

#### Relationship

Relationship changes after successful interactions and is user-scoped. Any cache must be invalidated after `record_interaction()` and must preserve concurrent-update semantics. It should not be treated as static Identity.

#### Conversation

Conversation history changes whenever User or Assistant messages are saved. A long-lived cache would be immediately sensitive to ordering and invalidation. A request-local history snapshot may be useful, but tool-loop semantics must first decide whether each reasoning step should see newly persisted messages or the original request snapshot.

## 6. Future Runtime Model

The target lifecycle is:

```text
Request Context
    ├── companion_id
    ├── user_id
    ├── conversation_id
    ├── current message
    ├── current message id
    └── request-scoped Candidate contexts
          ↓
ContextAssembler
    ├── Identity resolution
    ├── Memory retrieval
    ├── Relationship retrieval
    ├── Emotion Candidate evaluation/reuse
    ├── Conversation retrieval
    └── optional capability context collection
          ↓
AgentContext
          ↓
Agent Execution
    ├── Prompt Formatter / AgentBrain
    ├── LLM
    └── optional tool loop and repeated assembly
          ↓
Final Assistant Response
          ↓
Assistant Message Persistence
          ↓
State Commit
    ├── Relationship interaction
    ├── Companion Emotion Candidate
    └── Avatar Candidate
```

“State Commit” in this target model applies only to state already governed by the success boundary. It must not silently redefine the current independent Memory write behavior.

The target responsibility split is:

| Component | Responsibility |
| --- | --- |
| Runtime Builder | Creates and wires one `ContextAssembler` with existing Providers and Builders |
| ChatService | Owns request execution contexts, message persistence, and success-gated commits |
| ConversationOrchestrator | Coordinates reasoning and delegates context assembly |
| ContextAssembler | Reads existing sources and creates `AgentContext`; owns no persistent data |
| AgentController / AgentLoop | Executes the generic reasoning/tool loop |
| Prompt Formatter | Deterministically converts `AgentContext` to prompt text |
| Domain Services/Repositories | Own state validation and persistence |

## 7. Dual-path Migration Plan

### Phase 1: Current compatibility state

- Keep both paths operational.
- Keep characterization tests for the legacy path.
- Keep direct tests for `ContextAssembler` and Orchestrator delegation.

Status: Current.

### Phase 2: Wire ContextAssembler in the production Runtime Builder

- Construct `ContextAssembler` from the same Memory, Personality, Relationship, Emotion, and Conversation dependencies already supplied to the Orchestrator.
- Inject it into `ConversationOrchestrator`.
- Do not change `AgentContext`, prompt formatting, Provider contracts, or persistence behavior.
- Run equivalent-context and full runtime regression tests.

Status: Future.

### Phase 3: Observe and compare production behavior

- Verify prompt output remains byte-for-byte or semantically identical according to existing formatter tests.
- Verify tool-loop steps continue to receive accumulated observations.
- Verify Emotion Candidate is produced before Avatar and Voice derivation.
- Verify Memory processing and persistence call counts remain understood across multiple reasoning steps.

Status: Future.

### Phase 4: Remove the legacy assembly branch

- Remove direct `AgentContext` construction from `ConversationOrchestrator.reason()` only after the production builder has used the assembler successfully and all compatibility tests pass.
- Retain domain-specific helper behavior only where it remains an Orchestrator responsibility; otherwise move it behind existing Provider/Builder boundaries.
- Make `ContextAssembler` the single AgentContext assembly entry point.

Status: Future.

## 8. Next Recommendation

The next change should be a behavior-preserving production wiring step, not another context feature.

Recommended sequence:

1. Add a runtime-builder test proving that one configured `ContextAssembler` is injected into the production Orchestrator.
2. Add an equivalence test comparing legacy and assembler-produced `AgentContext` values for the same dependencies.
3. Test a multi-step tool loop so repeated assembly and observation accumulation remain correct.
4. Test the Emotion Candidate → Avatar/Voice ordering through the assembler path.
5. Inject `ContextAssembler` in `backend/app/core/runtime/builder.py`.
6. Keep the legacy branch temporarily as rollback compatibility.
7. Remove the legacy branch only in a later, separately verified step.

Do not introduce caching during this migration. Cache design depends on explicit invalidation, concurrency, and per-request snapshot semantics and should follow only after `ContextAssembler` becomes the sole production assembly path.
