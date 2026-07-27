# v0.26 Companion Personality Foundation Design

## Goal

Add one persistent Companion identity whose latest immutable profile is
loaded for every ChatService request and injected into Agent reasoning
without modifying AgentLoop, AgentController, or Runtime.

## CompanionProfile

`app/core/companion` defines a frozen, keyword-only CompanionProfile
with `name`, `personality`, `speaking_style`, default UUID4
`companion_id`, and default UTC-aware `created_at` and `updated_at`.

The model has no Store, Service, Runtime, or Agent dependency.

## Store and Service

CompanionStore is a Protocol with `save`, `get`, `get_default`, and
`update`. SQLiteCompanionStore uses an independent configured database
and a `companion_profiles` table containing all CompanionProfile fields.
All SQL is parameterized and UTC times use ISO 8601.

`get_default` orders by `created_at ASC, companion_id ASC` and returns
the first profile. No active flag, user mapping, or multi-Companion
routing is added.

CompanionService depends only on CompanionStore and exposes
`create_companion`, `get_companion`, and `update_profile`.
Missing get/update raises `KeyError(companion_id)`. Update performs
`get -> dataclasses.replace -> UTC updated_at -> store.update`, preserving
`companion_id` and `created_at`.

## Default Profile

Settings adds `companion_database_path`, loaded from
`COMPANION_DATABASE_PATH` with default `data/companion.db`.

Builder opens SQLiteCompanionStore and calls `get_default`. If a profile
exists, it reuses it. Otherwise it loads the existing
`app/core/config/personality.json` and creates exactly one profile:

- `name <- name`
- `personality <- ", ".join(traits)`
- `speaking_style <- style`

The JSON file remains the sole bootstrap personality source.

## CompanionExecutionContext

A ContextVar holds optional CompanionExecutionContext containing only
one immutable CompanionProfile snapshot. Bind returns a token and reset
uses that token. No Service, Store, Runtime, AgentState, or controller
is stored.

ContextVar semantics isolate concurrent async tasks and restore prior
values on success, exception, and cancellation.

## ChatService

ChatService additionally depends on CompanionService and the selected
`companion_id`.

For each request:

1. Persist the user ConversationMessage.
2. Load the current CompanionProfile by ID.
3. Bind CompanionExecutionContext.
4. Await AgentController.run.
5. Reset the ContextVar in `finally`.
6. Persist the assistant message only after success.

Missing profile errors propagate after preserving the user message and
before binding or invoking Agent. Agent errors propagate after context
reset, with no assistant placeholder or rollback.

## Agent Prompt Integration

ConversationOrchestrator.reason reads the current Companion context.
When present, its profile takes precedence over the legacy
PersonalityProvider. When absent, existing PersonalityProvider behavior
is unchanged.

AgentContext continues to carry personality data as an object.
Prompt formatting recognizes CompanionProfile fields and emits:

```text
Name: ...
Personality: ...
Speaking Style: ...
```

AgentLoop, AgentController, and Runtime do not know about Companion.

## Builder and Container

`build_chat_service` receives the existing AgentController plus
Conversation and Companion database paths. It creates Conversation and
Companion Services, bootstraps/reuses the default profile, and injects
its ID into ChatService.

The lazy application container passes the configured independent paths
and continues to reuse the Runtime's only AgentController.

## Testing

- Profile UUID, UTC, keyword-only, and frozen semantics.
- SQLite save/get/update, cross-instance restore, stable default
  selection, and UTC restoration.
- Service CRUD, immutable update, and missing errors through a Fake
  Protocol implementation.
- Context default, token reset, nested restoration, and asyncio
  concurrency isolation.
- ChatService load/bind/reset order, latest profile usage, missing
  profile, Agent failure, and cancellation-safe reset.
- Orchestrator precedence/fallback and prompt field formatting.
- Settings independent database path.
- Builder bootstrap once, cross-instance ID stability, legacy JSON
  mapping, and existing AgentController reuse.
- Full Conversation, Agent, Task, Memory, Execution, Planning, and
  Action regression.

## Boundaries

This phase adds no emotion system, Voice, Vision, avatar animation, LLM
personality generation, multi-Companion routing, user binding, store,
growth system, or marketplace. It does not modify AgentLoop,
AgentController, or Runtime.

Existing uncommitted v0.20-v0.25 work remains the baseline and is not
reset, restored, cleaned, or overwritten.
