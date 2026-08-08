# Companion Proactive Behavior Architecture v0.1

## Document Status

- Scope: architecture analysis and future design only
- Current implementation changes: none
- Proactive Engine status: **Future / Planned**
- Scheduler status: **Future / Planned**
- Delivery Pipeline status: **Future / Planned**

This document is based on the current Companion Backend code and the existing Identity, ContextAssembler, Memory, Relationship, and Companion Emotion boundaries. It does not claim that proactive behavior is currently implemented.

## 1. Current Reactive Architecture

### 1.1 Current capability

Companion currently operates as a reactive system. A runtime turn starts only after an external caller supplies a user message.

The production path is:

```text
User Input
    ↓
ChatService / CompanionRuntime
    ↓
ConversationOrchestrator
    ↓
ContextAssembler
    ↓
AgentContext
    ↓
Prompt Formatter / Agent Runtime
    ↓
LLM
    ↓
Assistant Response
```

The existing `ContextAssembler` reads the current request and composes context from existing providers:

- Companion Identity and Personality;
- query-aware Memory through `AgentMemoryProvider` and `MemoryRetriever`;
- persisted Relationship state;
- persisted Companion Emotion baseline plus a request-level Emotion Candidate;
- recent Conversation history;
- capability context such as Voice and Avatar when supplied by the runtime.

The current `ChatService` owns important success boundaries. It persists the user message before Agent execution, persists the Assistant message after a successful reply, and only then updates Relationship and commits request-level Emotion and Avatar candidates. Failures in those secondary updates are fail-open.

### 1.2 Existing supporting capabilities

Current code provides useful inputs for future proactive decisions:

| Capability | Current role | Proactive relevance |
| --- | --- | --- |
| Companion Identity | Canonical definition of who Companion is | Determines stable identity and behavior constraints |
| ContextAssembler | Builds `AgentContext` for a reactive Agent decision | Provides a pattern for read-only context composition, but is not a proactive scheduler |
| MemoryPolicy | Decides which candidates are suitable for long-term Memory | Helps keep future trigger inputs meaningful; it does not schedule behavior |
| MemoryRetriever | Performs query-aware Memory ranking | Can support trigger evidence lookup when given a trigger-derived query |
| Memory Lifecycle design | Defines metadata-first lifecycle semantics | Future lifecycle state can prevent stale or superseded Memory from triggering behavior |
| Relationship | Persists per-user familiarity, trust, affection, interaction count, and interaction time | Supplies relationship-sensitive decision inputs |
| Companion Emotion | Persists per-user Companion emotional state | Supplies current state without becoming a trigger scheduler |
| Emotion Candidate | Request-local proposed Emotion state | Must not be treated as persisted state before its owning transaction commits |
| EventBus | Publishes conversation-turn notifications | Not a scheduler, durable queue, or proactive delivery channel |

Memory Lifecycle is currently an approved architecture design. The production Memory model does not yet enforce lifecycle states such as ACTIVE, SUPERSEDED, EXPIRED, or ARCHIVED.

### 1.3 What does not currently exist

The repository currently has no production implementation of:

- a Proactive Engine;
- a scheduler or clock-driven trigger source;
- proactive trigger persistence;
- a proactive decision history;
- a proactive message generation request contract;
- a `ProactiveMessage` delivery pipeline;
- Desktop proactive notifications;
- Hardware wake-up behavior;
- autonomous LLM loops.

Consequently, Companion cannot initiate a conversation by itself in the current production architecture.

## 2. Why Proactive Companion Needs a New Layer

### 2.1 Why reactive chat is not enough

Reactive chat is appropriate for direct question-and-answer interaction, but long-term companionship also requires context-sensitive initiative. A purely reactive system cannot:

- follow up on a previously important event at an appropriate time;
- acknowledge a long period without interaction;
- offer a restrained check-in when relationship history supports it;
- surface a relevant unresolved Memory without requiring the user to remember it first;
- express continuity between sessions.

Adding initiative directly to `ChatService`, `ContextAssembler`, or Memory would create the wrong ownership:

- `ChatService` is a user-request transaction boundary;
- `ContextAssembler` composes context but should not decide when work begins;
- Memory owns user history, not outbound behavior;
- Relationship owns relationship state, not message delivery;
- Emotion owns Companion state, not autonomous execution.

A separate Proactive Engine is therefore needed to evaluate trigger signals, read existing state, apply interruption policy, and request a message without taking ownership of any source domain.

## 3. Proactive Engine Responsibility

### 3.1 Target flow

```text
Trigger Signal
    ↓
Proactive Engine
    ↓
Context Read
    ↓
Decision Policy
    ↓
Message Generation Request
    ↓
ProactiveMessage Delivery Port
```

### 3.2 Responsibilities

The future Proactive Engine should:

1. receive a normalized trigger signal;
2. reject malformed, stale, duplicated, or unsupported signals;
3. read the minimum required Identity, Memory, Relationship, Emotion, and recent interaction context through existing read boundaries;
4. construct a proactive decision input;
5. ask a deterministic Decision Policy whether a message is allowed;
6. produce a message generation request only when allowed;
7. submit the generated proactive message to a delivery port;
8. record content-free operational outcomes for frequency control and diagnostics.

The engine coordinates one bounded evaluation. It does not continuously invoke itself and does not own an autonomous reasoning loop.

### 3.3 Non-responsibilities

The Proactive Engine does not own or implement:

- LLM inference;
- Memory creation, storage, lifecycle transitions, or retrieval ranking internals;
- Relationship updates;
- persisted Emotion State or Emotion Candidate commits;
- `ChatService`;
- final prompt formatting;
- delivery transport implementations;
- Desktop notifications;
- Hardware wake-up;
- scheduling infrastructure.

It consumes these capabilities through explicit interfaces and treats them as independent domains.

## 4. Trigger Model

### 4.1 Trigger Signal

> **Future / Planned**

A Trigger Signal is an immutable notification that something may justify evaluating proactive behavior. It is not permission to send a message.

Recommended logical fields:

```text
trigger_id
trigger_type
user_id
occurred_at
reason_code
subject_reference (optional)
metadata (bounded, non-sensitive)
```

Rules:

- every signal is scoped to one user;
- `trigger_id` supports deduplication;
- timestamps are UTC and timezone-aware;
- raw Memory content and generated messages should not be copied into trigger metadata;
- a signal expires after a type-specific evaluation window;
- multiple signals may be coalesced into one evaluation.

### 4.2 Time Trigger

A Time Trigger represents a time condition, not a scheduler implementation.

Examples:

- a configured local-time check-in window begins;
- a follow-up time associated with an important event arrives;
- the duration since the last successful interaction crosses a policy threshold.

Guardrails:

- respect the user's local timezone when available;
- prohibit messages during quiet hours;
- avoid exact-timing promises without reliable scheduling infrastructure;
- a missed window should expire rather than create a burst of delayed messages;
- time alone should normally be a weak signal and require contextual support.

The source that emits Time Triggers is **Future / Planned**. v0.1 does not introduce a scheduler.

### 4.3 Memory Trigger

A Memory Trigger indicates that an eligible Memory may warrant a follow-up.

Examples:

- a user previously mentioned an upcoming exam or appointment;
- an important Experience Memory reaches a follow-up window;
- a Preference Memory supports a relevant, low-friction suggestion.

Rules:

- only Memory accepted by MemoryPolicy may participate;
- the trigger should reference Memory by ID or stable subject, not duplicate its content;
- future lifecycle-aware evaluation must exclude SUPERSEDED, EXPIRED, and ARCHIVED Memory;
- Profile or Identity Memory must not create repetitive greetings;
- low-importance or ambiguous Memory should not independently justify interruption;
- the Proactive Engine asks the Memory Provider for evidence and never reads SQLite directly.

Current limitation: production Memory Lifecycle filtering is not implemented yet. Until it exists, a future implementation must use conservative eligibility rules and must not present lifecycle-aware triggering as complete.

### 4.4 Relationship Trigger

A Relationship Trigger represents a relationship condition suitable for evaluation.

Examples:

- a sufficiently familiar relationship permits a gentle check-in after inactivity;
- a relationship milestone is reached;
- interaction history supports a less formal but still bounded message.

Rules:

- `RelationshipState` remains the only source of relationship measurements;
- low familiarity or trust reduces proactive frequency rather than increasing it;
- interaction count alone never guarantees a message;
- proactive messages must not manufacture intimacy;
- the trigger must not update relationship state merely because it was evaluated or delivered;
- any future relationship update follows its own successful-interaction transaction boundary.

### 4.5 Emotion Trigger

An Emotion Trigger represents a persisted Companion Emotion condition that may influence whether and how to initiate contact.

Examples:

- a calm or concerned persisted state may support a restrained follow-up when Memory also provides a reason;
- high arousal may suppress initiative to avoid erratic behavior;
- neutral state may allow ordinary check-ins within frequency limits.

Rules:

- use `app.modules.emotion.EmotionState`, scoped by `user_id`, as the persisted Companion Emotion source;
- do not use `app.core.emotion.EmotionState`, which represents user emotion detection;
- never treat an uncommitted request-level Emotion Candidate as durable trigger input;
- Emotion alone should normally adjust a decision, not create an unsolicited message;
- trigger evaluation is read-only and must not commit a new Emotion State.

### 4.6 Trigger combination

One trigger may be insufficient. The Decision Policy should support corroboration:

```text
Time window
  + important active Memory
  + acceptable Relationship state
  + safe Emotion state
  + frequency budget
  → eligible proactive decision
```

Signals for the same user and subject should be coalesced before message generation. Evaluation must be deterministic for the same state snapshot and policy configuration.

## 5. Decision Policy

### 5.1 Purpose

> **Future / Planned**

The Decision Policy answers one question: **Should Companion initiate one message for this user now?**

It returns a decision rather than performing delivery. A recommended decision contains:

```text
should_send
reason_code
priority
not_before
expires_at
generation_intent (optional)
suppression_reason (optional)
```

It must not contain a final prompt or generated message.

### 5.2 Required inputs

The policy consumes a bounded snapshot:

- trigger type and age;
- Companion Identity behavior constraints;
- selected active Memory evidence;
- persisted Relationship state;
- persisted Companion Emotion state;
- last user and Assistant interaction times;
- recent proactive delivery outcomes;
- quiet hours and user opt-in settings when such settings exist.

Absence of required safety or consent information should suppress rather than permit delivery.

### 5.3 Decision sequence

Recommended order:

1. **Validity gate**: supported, fresh, non-duplicate trigger.
2. **Consent gate**: proactive behavior enabled for the user.
3. **Quiet-time gate**: current time is within an allowed window.
4. **Conversation gate**: no active or very recent user conversation.
5. **Evidence gate**: the trigger has sufficient Memory, Relationship, or explicit time evidence.
6. **State gate**: Relationship and Emotion do not advise suppression.
7. **Frequency gate**: user, trigger type, and subject budgets allow one message.
8. **Relevance gate**: the intent is timely, useful, and not a repeat.
9. **Decision**: allow one generation request or return a suppression reason.

### 5.4 Fail-closed decision, fail-open product behavior

If proactive context reads or policy evaluation fail, the proactive message is suppressed. Normal reactive chat continues unaffected.

This differs from optional context enrichment in reactive chat: an unsolicited message requires stronger evidence, so uncertainty should not result in delivery.

## 6. Frequency Control and Interruption Management

### 6.1 Objectives

Frequency control protects user attention and prevents repetitive or escalating outreach.

The future design should support:

- global per-user cooldown;
- per-trigger-type cooldown;
- per-subject cooldown;
- daily and weekly message budgets;
- quiet hours;
- recent-conversation suppression;
- duplicate-intent suppression;
- exponential backoff after ignored messages;
- immediate opt-out.

### 6.2 Recommended conservative defaults

Exact values require product validation. Initial policy should favor silence:

- no more than one proactive message in a configurable daily window;
- a multi-day cooldown for the same Memory subject;
- suppress while a user conversation is active or shortly after one;
- suppress if the previous proactive message has no user response;
- increase cooldown after repeated non-response;
- never batch missed time triggers into multiple messages.

These are design defaults, not current runtime constants.

### 6.3 Frequency state

Frequency control needs a small future operational record separate from Memory, Relationship, and Emotion. It should store only delivery metadata such as:

- user ID;
- trigger type and subject fingerprint;
- decision time;
- delivery outcome;
- last proactive interaction time;
- consecutive non-response count.

It must not store full prompts, private Memory content, or duplicate conversation history. This is operational policy state, not a new relationship or Memory source.

### 6.4 User control

Future user-facing settings should include:

- proactive messages enabled/disabled;
- quiet hours;
- preferred frequency;
- allowed trigger categories;
- temporary pause.

Without explicit settings in the current model, proactive delivery should remain disabled by default during migration.

## 7. Message Generation Boundary

### 7.1 Message Generation Request

> **Future / Planned**

After an allow decision, the Proactive Engine creates a bounded generation request. It describes intent and context references; it does not format the final LLM prompt.

Recommended logical fields:

```text
request_id
user_id
companion_id
decision_reason
intent
selected_memory_references
relationship_context
emotion_context
conversation_summary_reference (optional)
constraints
expires_at
```

### 7.2 Generation ownership

A separate Message Generation boundary should:

- resolve the approved Identity and generation context;
- use the existing Agent/LLM capability through a dedicated application interface;
- delegate final formatting to the Prompt Formatter;
- return one generated text candidate;
- avoid tools and autonomous loops by default for v0.1;
- reject generation after the request expires.

The Proactive Engine does not call an LLM provider directly and does not build system prompts.

### 7.3 Safety after generation

Before delivery, a lightweight post-generation gate should verify:

- non-empty text;
- bounded length;
- no internal prompt or metadata leakage;
- continued freshness of the request;
- delivery budget has not been consumed concurrently.

Generation failure results in no delivery and does not affect reactive chat or domain state.

## 8. ProactiveMessage Delivery Port Design

### 8.1 Purpose

The `ProactiveMessageDeliveryPort` is the selected boundary between Backend proactive decision-making and an external interaction surface.

Conceptual contract:

```text
deliver(ProactiveMessage) → DeliveryResult
```

Recommended message fields:

```text
message_id
user_id
companion_id
text
created_at
expires_at
channel_hint (optional)
correlation_id
```

Recommended result fields:

```text
status: delivered | rejected | unavailable | failed
delivered_at (optional)
channel (optional)
error_code (optional)
```

### 8.2 Boundary rules

- the port exposes capability, not transport details;
- Backend does not know Electron IPC, notification APIs, device protocols, or hardware wake commands;
- delivery implementations do not read Memory, Relationship, Emotion, or Identity repositories;
- a delivery result reports transport outcome only;
- delivery success is not equivalent to user engagement;
- retries must be bounded and idempotent by `message_id`;
- expired messages must be rejected;
- delivery failure must not alter Memory, Relationship, or Emotion.

### 8.3 Future adapters

Potential adapters are explicitly **Future / Planned**:

- Desktop in-app inbox adapter;
- Desktop notification adapter;
- Hardware display or speaker adapter;
- mobile or cloud push adapter.

This v0.1 design does not select or implement any adapter.

## 9. Integration Boundary

### 9.1 Read boundaries

The future engine should depend on read-oriented interfaces:

| Source | Read purpose | Forbidden coupling |
| --- | --- | --- |
| IdentityResolver | Resolve Companion identity and behavior constraints | No identity mutation |
| AgentMemoryProvider | Retrieve relevant eligible Memory | No Repository or SQLite access |
| RelationshipProvider | Read persisted relationship snapshot | No relationship update |
| EmotionProvider | Read persisted Companion Emotion | No Candidate creation or commit |
| ConversationProvider | Read recent interaction timing/history | No ChatService invocation |

### 9.2 ContextAssembler relationship

The existing `ContextAssembler` is designed around an `AgentState` created from a user message. A proactive trigger is not a user message and should not be disguised as one merely to reuse that API.

Future integration should reuse the same providers and context value objects, not force proactive evaluation through the reactive `ContextAssembler` contract. After a proactive decision is allowed, a dedicated generation-context adapter may translate approved proactive context into the existing Agent generation boundary without changing the meaning of user input.

This prevents:

- fake user messages in Conversation history;
- Memory extraction from synthetic input;
- accidental Relationship increments;
- Emotion Candidate commits caused by proactive evaluation;
- tool-loop activation without user intent.

### 9.3 ChatService relationship

The Proactive Engine must not call `ChatService.chat()` as if the proactive message were user input. `ChatService` remains the transaction boundary for reactive user turns.

If future product behavior stores a delivered proactive message in Conversation history, that operation should use a dedicated proactive-message persistence service with explicit role and delivery status. It must not trigger reactive user-message extraction or interaction updates.

### 9.4 Domain update boundaries

- Trigger evaluation is read-only.
- Suppressed decisions change no domain state except optional operational decision metadata.
- Generation changes no Memory, Relationship, or Emotion state.
- Delivery changes only delivery operational state.
- Relationship changes require a later real, successful user interaction.
- Emotion Candidate semantics remain request-scoped to their owning interaction and are not reused by proactive evaluation.
- Memory Lifecycle remains responsible for Memory maintenance, not proactive scheduling.

## 10. Failure and Concurrency Model

### 10.1 Failure behavior

| Failure | Required behavior |
| --- | --- |
| Trigger source unavailable | No proactive evaluation; reactive chat unaffected |
| Identity unavailable | Suppress decision |
| Memory/Relationship/Emotion read fails | Suppress unless the trigger policy explicitly permits safe operation without it |
| Decision Policy fails | Suppress decision |
| Message generation fails | Do not deliver |
| Delivery fails | Record bounded operational failure; do not mutate domain state |
| Diagnostics fail | Continue bounded execution without exposing private content |

### 10.2 Concurrency

Future implementation needs per-user decision serialization or optimistic idempotency so simultaneous trigger signals cannot bypass frequency limits.

Recommended invariant:

```text
At most one active proactive decision/delivery attempt
per user and policy window.
```

The engine should re-check frequency eligibility immediately before delivery because generation may take time.

## 11. Observability and Privacy

Future diagnostics should record content-free facts:

- trigger type;
- decision allow/suppress;
- reason code;
- evaluation latency;
- generation success/failure;
- delivery status;
- cooldown and budget counters.

Do not log:

- raw Memory content;
- full Conversation history;
- final generated message text by default;
- private Identity metadata;
- user audio;
- prompt contents.

Operational records should have explicit retention limits and remain separate from long-term Memory.

## 12. Future Migration Plan

### Phase 1: Contracts and deterministic policy

Status: **Future / Planned**

- define immutable Trigger Signal and Decision models;
- define Proactive Decision Policy interface;
- define `ProactiveMessageDeliveryPort` and delivery result;
- implement policy unit tests with an in-memory delivery fake;
- keep proactive delivery disabled by default;
- do not add a scheduler.

### Phase 2: Manual and test trigger ingress

Status: **Future / Planned**

- add an internal application entry point for explicit test signals;
- read Identity, Memory, Relationship, Emotion, and Conversation through providers;
- verify suppression, cooldown, deduplication, and idempotency;
- do not expose a public API until authorization is designed.

### Phase 3: Message generation boundary

Status: **Future / Planned**

- add a dedicated generation request interface;
- reuse Agent/LLM capability without calling `ChatService`;
- keep Prompt Formatter responsible for formatting;
- disable tool loops for initial proactive generation;
- add pre-delivery safety and freshness checks.

### Phase 4: Operational frequency state

Status: **Future / Planned**

- persist minimal cooldown, budget, idempotency, and outcome metadata;
- keep it separate from Memory and Relationship;
- add per-user serialization or optimistic concurrency;
- add privacy-preserving diagnostics.

### Phase 5: Simple trigger sources

Status: **Future / Planned**

- begin with one bounded time-window trigger source and one Memory follow-up trigger;
- require opt-in and quiet-hour configuration;
- do not introduce a general-purpose distributed scheduler;
- validate interruption rates before enabling more trigger types.

### Phase 6: Delivery adapters

Status: **Future / Planned**

- implement one adapter behind `ProactiveMessageDeliveryPort`;
- start with an in-app inbox or foreground Desktop surface;
- add notifications or Hardware adapters only after consent, reliability, and expiration semantics are proven;
- keep transport-specific retries outside the Proactive Engine.

### Phase 7: Relationship and Emotion refinement

Status: **Future / Planned**

- tune decision weights from measured user feedback;
- allow Relationship and persisted Companion Emotion to adjust frequency and tone;
- continue prohibiting trigger evaluation from updating those domains;
- introduce no autonomous LLM loop.

## 13. Design Rules and Non-goals

The architecture must preserve these rules:

1. Reactive chat remains functional when all proactive components are unavailable.
2. Trigger Signal means “evaluate,” never “send immediately.”
3. The Decision Policy is deterministic and testable without an LLM.
4. Proactive generation is separate from reactive `ChatService` transactions.
5. Domain providers remain the only read boundaries for Identity, Memory, Relationship, and Emotion.
6. Proactive evaluation does not commit Emotion Candidates or change Relationship state.
7. The Delivery Port hides Desktop, push, and Hardware transport details.
8. Frequency control defaults to silence under uncertainty.
9. No user-scoped proactive behavior runs without an explicit future consent model.
10. No proactive component becomes a second source of Identity, Memory, Relationship, or Emotion truth.

This v0.1 design explicitly does not implement:

- a scheduler;
- push delivery;
- Desktop notifications;
- Hardware wake-up;
- autonomous or recursive LLM execution;
- proactive Memory storage;
- prompt formatting;
- a new ContextAssembler schema;
- external services;
- a complex distributed scheduling system.

## 14. Recommended Target Architecture

```text
Future Trigger Sources
  ├── Time Trigger
  ├── Memory Trigger
  ├── Relationship Trigger
  └── Emotion Trigger
          ↓
      Trigger Signal
          ↓
     Proactive Engine
          ├── IdentityResolver (read)
          ├── AgentMemoryProvider (read)
          ├── RelationshipProvider (read)
          ├── EmotionProvider (read)
          └── ConversationProvider (read)
          ↓
     Decision Policy
          ├── consent
          ├── relevance
          ├── quiet hours
          ├── frequency budget
          └── interruption control
          ↓
 Message Generation Request
          ↓
 Agent/LLM Generation Boundary
          ↓
      ProactiveMessage
          ↓
 ProactiveMessageDeliveryPort
          ↓
 Future Delivery Adapter
```

The recommended first implementation milestone is not scheduling. It is a deterministic, testable Proactive Engine contract with manual trigger ingress, conservative decision policy, and an in-memory Delivery Port adapter. This establishes domain boundaries before any user-facing interruption capability is enabled.
