# Conversation Orchestrator v0.2

## 1. Purpose

The Conversation Orchestrator is the backend coordination boundary for a single conversational turn. It transforms an accepted interaction request into a response by coordinating context, memory, personality, model, and output capabilities through abstract contracts.

The orchestrator owns the workflow of a turn. It does not own the domain logic or persistence mechanisms of the capabilities it coordinates.

## 2. Responsibilities

The orchestrator is responsible for:

- accepting a normalized conversation request from the API or another interaction adapter;
- creating and maintaining turn-scoped execution context;
- deciding which conversational capabilities participate in the turn;
- requesting relevant conversational context and long-term memory;
- requesting personality and behavioral guidance;
- assembling a model-ready generation request from capability outputs;
- invoking a model capability through a provider-independent boundary;
- coordinating optional response enrichment and delivery instructions;
- returning a normalized conversation result to the caller;
- recording turn outcomes through an abstract conversation-recording boundary;
- applying timeouts, cancellation, fallback policy, and observability across the workflow.

These responsibilities describe orchestration decisions only. Each participating capability remains authoritative for its own data and behavior.

## 3. Boundaries and Non-responsibilities

The orchestrator must not:

- expose HTTP, WebSocket, device, or user-interface protocols directly;
- authenticate users or authorize access;
- store conversations, memories, profiles, or model outputs directly;
- implement memory ranking, summarization, or retention policy;
- define personality traits or evaluate personality rules;
- implement prompts, inference engines, or provider-specific LLM behavior;
- interpret avatar, speech, or hardware protocols;
- control hardware or presentation surfaces directly;
- become a service locator containing concrete infrastructure dependencies;
- contain durable cross-turn state that belongs to another capability.

The API layer owns transport concerns. Domain capabilities own their rules. Infrastructure adapters own provider and persistence details. The orchestrator depends only on stable capability contracts between these boundaries.

## 4. Architecture

```mermaid
flowchart LR
    Client["Interaction Client"]
    API["API / Interaction Adapter"]
    Orchestrator["Conversation Orchestrator"]

    Context["Conversation Context"]
    Memory["Memory Capability"]
    Personality["Personality Capability"]
    Model["Model Capability"]
    Recorder["Conversation Recorder"]
    Output["Output Capability"]

    Client --> API
    API -->|"Normalized request"| Orchestrator
    Orchestrator -->|"Context query"| Context
    Orchestrator -->|"Memory query"| Memory
    Orchestrator -->|"Behavior query"| Personality
    Orchestrator -->|"Generation request"| Model
    Orchestrator -->|"Turn outcome"| Recorder
    Orchestrator -->|"Delivery intent"| Output
    Orchestrator -->|"Normalized result"| API
    API --> Client
```

Arrows represent dependency direction and message exchange, not ownership. Capabilities may be implemented by in-process modules, plugins, remote services, or future hardware-facing adapters without changing the orchestration boundary.

## 5. Turn-scoped State

The orchestrator may maintain ephemeral state while a turn is active, including:

- request and correlation identifiers;
- actor and conversation references supplied by the caller;
- deadlines and cancellation state;
- capability results selected for the current turn;
- fallback and degradation decisions;
- trace metadata and outcome status.

This state ends with the turn. Any information that must survive the turn is passed to an owning capability through an abstract contract.

## 6. Message Flow

### 6.1 Standard turn

```mermaid
sequenceDiagram
    autonumber
    participant A as API Adapter
    participant O as Orchestrator
    participant C as Context Capability
    participant M as Memory Capability
    participant P as Personality Capability
    participant L as Model Capability
    participant R as Conversation Recorder
    participant X as Output Capability

    A->>O: Submit normalized conversation request
    O->>O: Establish turn context and deadline
    par Gather conversational inputs
        O->>C: Request recent conversation context
        C-->>O: Return context snapshot
        O->>M: Request relevant memory
        M-->>O: Return ranked memory references
        O->>P: Request behavioral guidance
        P-->>O: Return personality guidance
    end
    O->>L: Submit provider-independent generation request
    L-->>O: Return generated response
    O->>R: Record normalized turn outcome
    R-->>O: Acknowledge outcome
    opt Output enrichment requested
        O->>X: Submit response and delivery intent
        X-->>O: Return output metadata
    end
    O-->>A: Return normalized conversation result
```

### 6.2 Flow rules

1. The caller normalizes transport-specific input before invoking the orchestrator.
2. The orchestrator creates a deadline-bound turn context and propagates it to every capability.
3. Independent context inputs may be requested concurrently when their contracts permit it.
4. The orchestrator combines capability outputs without changing their meaning or assuming their storage format.
5. The model capability receives a provider-independent request and returns a provider-independent result.
6. Durable recording is delegated to the recording capability; the orchestrator retains no permanent copy.
7. Output enrichment is optional and must not change the canonical textual response.
8. The normalized result is returned to the caller, which maps it back to the transport protocol.

## 7. Future Interface Definitions

The following interfaces are conceptual contracts. They define architectural expectations only and do not prescribe programming language types, transport protocols, persistence formats, or concrete implementations.

### Conversation Orchestration Contract

- **Accepts:** a normalized request, caller-provided identity references, conversation reference, input content, turn options, and execution metadata.
- **Returns:** a normalized result containing response content, outcome status, correlation metadata, and optional delivery metadata.
- **Guarantees:** one bounded orchestration attempt per accepted turn and propagation of deadline, cancellation, and trace context.

### Conversation Context Contract

- **Accepts:** conversation reference and a context selection request.
- **Returns:** an immutable snapshot of recent conversational context.
- **Owns:** conversation-history selection and representation semantics.

### Memory Query Contract

- **Accepts:** actor and conversation references plus a relevance query.
- **Returns:** ranked memory references with provenance and confidence metadata.
- **Owns:** retrieval, ranking, privacy filtering, and retention semantics.

### Personality Guidance Contract

- **Accepts:** actor reference, conversational situation, and response intent.
- **Returns:** behavioral constraints and style guidance.
- **Owns:** personality definition, consistency rules, and relationship-aware behavior.

### Model Generation Contract

- **Accepts:** a provider-independent generation request with selected context, guidance, constraints, and execution metadata.
- **Returns:** normalized generated content, completion status, and usage metadata when available.
- **Owns:** provider selection, prompt construction, inference, retries internal to the provider adapter, and provider-specific translation.

### Conversation Recording Contract

- **Accepts:** the normalized request, response, selected references, and turn outcome.
- **Returns:** an acknowledgement or a classified failure.
- **Owns:** durable storage, indexing, retention, and consistency policy.

### Output Capability Contract

- **Accepts:** canonical response content and a transport-neutral delivery intent.
- **Returns:** optional output metadata or a classified degradation result.
- **Owns:** speech, avatar, notification, device, and presentation-specific adaptation.

## 8. Failure Isolation and Degradation

Each capability call is an isolation boundary. A failure in one capability must be classified before the orchestrator decides whether the turn can continue.

| Capability failure | Default orchestration behavior |
| --- | --- |
| Conversation context unavailable | Continue only when the request can be handled without recent context; mark the result as degraded. |
| Memory unavailable | Continue without long-term memory; do not fabricate remembered information. |
| Personality unavailable | Use a neutral baseline behavior defined outside the orchestrator. |
| Model unavailable or deadline exceeded | End the turn with a classified generation failure; do not manufacture a successful response. |
| Recording unavailable | Preserve the response result, report recording degradation, and delegate retry policy to the recording boundary. |
| Output capability unavailable | Return the canonical response without optional enrichment. |

Failure handling follows these constraints:

- deadlines and cancellation propagate across every dependency call;
- retries are owned by the boundary best able to judge idempotency and provider behavior;
- optional capability failures do not cascade into unrelated capabilities;
- degraded results remain explicit in status and observability metadata;
- partial data is never presented as complete or authoritative;
- the orchestrator coordinates compensating decisions but does not implement infrastructure recovery mechanisms.

## 9. Design Principles

1. **Coordination over ownership:** the orchestrator manages the turn workflow but does not absorb capability logic.
2. **Stable abstract boundaries:** dependencies are expressed as contracts independent of frameworks, vendors, storage engines, and deployment topology.
3. **Turn-scoped state only:** durable state belongs to an authoritative capability.
4. **Replaceable capabilities:** any capability can evolve from an in-process module to a plugin or remote service without changing orchestration semantics.
5. **Explicit data provenance:** memory, context, and generated outputs retain their origin and confidence metadata across the workflow.
6. **Failure isolation:** optional failures degrade the turn predictably; critical failures terminate it explicitly.
7. **Deadline and cancellation propagation:** all work remains bounded by the lifecycle of the accepted turn.
8. **Deterministic workflow, flexible policy:** orchestration stages remain understandable while capability-specific policy stays behind its owning boundary.
9. **Observability by correlation:** every turn and dependency call carries consistent correlation and trace metadata.
10. **No transport leakage:** protocol details end at interaction adapters and never shape core orchestration contracts.

## 10. Evolution Boundary

Future planners, emotion engines, safety policies, multimodal processors, proactive interaction triggers, and hardware bridges may participate as additional capabilities. They must enter through explicit contracts, declare whether they are required or optional for a turn, and follow the same deadline, observability, and failure-isolation rules.

Adding a capability must not require the orchestrator to adopt that capability's internal data model or infrastructure concerns.
