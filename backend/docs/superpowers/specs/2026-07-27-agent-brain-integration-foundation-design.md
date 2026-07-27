# v0.30 Agent Brain Integration Foundation Design

## Goal

Introduce an optional `AgentBrain` module that converts the existing
`AgentContext` into a prompt, calls the v0.29 `LLMService`, and converts
`LLMResponse.content` into the existing `AgentDecision`. Integrate it into
`ConversationOrchestrator.reason()` without changing the default Runtime path.

## Current-Round Context Semantics

For v0.30, "Conversation Context" means:

- `conversation_id`
- current user message

The existing `AgentContext` remains unchanged and already carries:

- user and conversation identifiers
- current message
- relevant memories
- Companion personality snapshot or legacy personality
- emotion
- tool definitions
- tool observations
- current tasks

This stage does not load `ConversationMessage` history, inject
`ConversationService`, add a context window, summarize history, or introduce
token-budget logic.

## Architecture

```text
AgentContext
     ↓
AgentBrain
     ├── build_prompt_context()
     ├── LLMService
     │       ↓
     │   LLMProvider
     └── parse_agent_decision()
             ↓
        AgentDecision
```

`AgentBrain` lives at `app/modules/agent/brain.py` because it coordinates the
module-layer `LLMService`. Placing it in `app/core/agent` would create an
invalid Core-to-Module dependency.

The dependency direction is:

```text
ConversationOrchestrator
        ↓
AgentBrain
        ↓
LLMService
        ↓
new LLMProvider Protocol
```

`AgentBrain` does not depend on ConversationService, MemoryService,
CompanionService, Runtime, AgentLoop, or AgentController.

## AgentBrain API

Create:

```python
class AgentBrain:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service

    async def reason(
        self,
        context: AgentContext,
    ) -> AgentDecision:
        prompt = build_prompt_context(context)
        response = await self.llm_service.generate(prompt)
        return parse_agent_decision(response.content)
```

The existing formatter remains the single source for prompt section ordering
and representation. The existing parser remains the single source for
converting plain text or tool-call JSON into `AgentDecision`.

The Brain does not mutate `AgentContext`, add prompt text, validate provider
metadata, inspect response IDs, or manage model lifecycle.

`LLMService` exceptions and decision parsing errors propagate unchanged.

## Orchestrator Integration

Extend `ConversationOrchestrator.__init__` with:

```python
agent_brain: AgentBrain | None = None
```

Store the optional reference as `self.agent_brain`.

`reason()` retains all existing context collection:

1. Retrieve memories for the current user and message.
2. Read tool definitions.
3. Select request Companion profile or legacy personality.
4. Read emotion and current tasks.
5. Construct the existing `AgentContext`.

After constructing that context:

```python
if self.agent_brain is not None:
    return await self.agent_brain.reason(context)

prompt = build_prompt_context(context)
output = await self.llm.generate(prompt)
return parse_agent_decision(output)
```

This preserves the exact legacy behavior when no Brain is injected.
`handle()` is unchanged and always uses the legacy LLM contract in v0.30.

## Builder and Runtime Boundary

Builder is not modified. The current production builder creates the legacy
`LLMProvider` whose `generate()` returns `str`; v0.29's new provider returns
`LLMResponse`. No Adapter has been approved yet.

Therefore:

- Default Runtime constructs no `AgentBrain`.
- Default Runtime continues through the legacy `reason()` branch.
- The new path is verified using a fake/new LLM Provider, `LLMService`,
  `AgentBrain`, and an explicitly constructed Orchestrator.
- A future Adapter/migration stage will define production assembly.

## Test Strategy

### AgentBrain Unit Tests

- Prompt contains Companion personality.
- Prompt contains memories.
- Prompt contains current message and conversation ID.
- Prompt retains tools, observations, and tasks.
- Exact prompt reaches the fake Provider through `LLMService`.
- Plain text becomes `FinalAnswer`.
- Existing tool-call JSON becomes `ToolCall`.
- A fake Provider exception propagates by identity.
- Invalid decision JSON follows the existing parser semantics.
- `AgentContext` is not modified.

### Orchestrator Integration Tests

- With `agent_brain`, Orchestrator gathers the normal context and delegates it.
- Full new chain works:

```text
Fake LLMProvider
    ↓
LLMService
    ↓
AgentBrain
    ↓
ConversationOrchestrator
```

- The new provider receives Personality, Memory, current conversation fields,
  tools, observations, and tasks in its prompt.
- The legacy `llm.generate()` is not called when a Brain is configured.
- Without a Brain, existing legacy behavior remains unchanged.
- `handle()` remains unchanged.

### Regression

- Existing Orchestrator, AgentLoop, AgentController, Runtime, and LLM tests
  pass unchanged.
- Full `uv run pytest` passes.
- Diff inspection confirms no edits to AgentLoop, AgentController, Runtime,
  Builder, ConversationService, Memory, Companion, or `AgentContext`.

## Explicit Non-Goals

v0.30 does not implement:

- LLM Adapter or Builder assembly.
- Historical conversation injection.
- Streaming.
- Native function calling or structured output schemas.
- RAG, embeddings, or token-window management.
- Retry, fallback routing, or model selection.
- Multi-Agent orchestration.

