# v0.21 Action Decision Foundation Design

## Goal

Add a deterministic decision layer that maps a TaskStep to a
Tool-oriented ActionDecision without executing it.

## Architecture

```text
TaskStep -> ActionResolver -> ActionDecision
```

The Action layer does not depend on Runtime, TaskService,
ExecutionEngine, ToolProvider, ToolRegistry, Tool instances, SQLite, or
LLM.

## ActionDecision

ActionDecision is a frozen, keyword-only dataclass with step ID, tool
name, and arguments, plus default UUID4 decision ID and UTC-aware
creation time.

Arguments remain a dict API and are shallow-copied in `__post_init__`.
Frozen semantics protect field references, not nested mutable content.

## Resolver Contract and Error

ActionResolver is an ABC with synchronous
`resolve(step: TaskStep) -> ActionDecision`.

ActionResolutionError inherits LookupError and represents the absence
of an explicit action rule.

## SimpleActionResolver

SimpleActionResolver accepts an optional mapping from exact Step titles
to `(tool_name, arguments)` tuples. Construction copies the outer map
and each arguments dict.

Resolution performs only exact dictionary lookup. A hit produces a new
ActionDecision with the current Step ID and copied rule values. It does
not alter the Step or internal rule. A miss raises:

```text
ActionResolutionError("No action rule for step: <title>")
```

No natural-language parsing, fuzzy matching, LLM call, or Registry
lookup is performed.

## Orchestrator and Builder

ConversationOrchestrator accepts optional ActionResolver and exposes
synchronous `resolve_action(step)`. It directly delegates or raises
`RuntimeError("ActionResolver is not configured")`.

Existing handle, reason, plan, and create_plan_steps methods are
unchanged and never invoke the Resolver or ExecutionEngine.

Builder injects a new empty-rule SimpleActionResolver. Its default
behavior is to reject every unknown Step explicitly. It is not bound to
Planner, Registry, Engine, or ToolProvider.

## Testing

- ActionDecision: UUID, UTC, frozen fields, and arguments copying.
- Resolver: ABC, exact matching, new decisions, outer/inner rule
  isolation, returned-argument isolation, unchanged Step, and exact
  missing-rule error.
- Orchestrator: exact delegation and missing-Resolver error.
- Builder: configured SimpleActionResolver and default rejection.
- Full regression covers ExecutionEngine, Planning, AgentLoop, and Tool
  System behavior.

## Workspace and Boundaries

Existing uncommitted v0.20 work is preserved as baseline. This phase
does not modify ExecutionEngine, AgentLoop, AgentController, Runtime,
AgentContext, Memory, EventBus, ToolExecutor, ToolProvider, TaskService,
or Tools. It adds no automatic execution, Scheduler, Worker, Queue,
Retry, Reflection, LLM Planner, or Multi-Agent behavior.
