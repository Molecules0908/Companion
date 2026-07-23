# v0.18 Planner Foundation Design

## Goal

Add an independent planning abstraction and decision model without
creating or executing Tasks or TaskSteps.

## Scope

This phase adds the core planning package, optional Orchestrator
delegation, Builder wiring, and tests. It does not modify AgentLoop,
AgentController, Runtime, AgentContext, Memory, EventBus, ToolExecutor,
TaskService, or Task models.

## PlanningDecision

PlanningDecision is a frozen, keyword-only dataclass with `goal: str`,
`steps: list[str]`, default UUID4 decision ID, and default UTC-aware
creation time.

`steps` uses `default_factory=list`. `__post_init__` assigns a defensive
copy through `object.__setattr__`, so caller-owned lists and different
decision instances do not share storage. The external API remains a
list. Frozen dataclass semantics freeze the field reference, not the
contents of the list; tuple conversion is intentionally out of scope.

## Planner Contract

Planner is an ABC with synchronous:

```python
def plan(self, goal: str) -> PlanningDecision
```

The planning package does not import or depend on TaskService, Runtime,
Tool, LLM, or infrastructure.

## SimplePlanner

SimplePlanner returns a new PlanningDecision with the goal unchanged
and an independent empty steps list. It performs no decomposition and
calls no external service.

## Orchestrator Integration

ConversationOrchestrator accepts optional `planner: Planner | None` and
stores it. Synchronous `plan(goal)` delegates directly to
`planner.plan(goal)`. Without a Planner it raises exactly:

```text
RuntimeError("Planner is not configured")
```

Existing handle and reason implementations are unchanged.

## Builder

Builder creates SimplePlanner and injects it into the existing
ConversationOrchestrator. Runtime itself remains unchanged. The
configured Planner is available as `runtime.orchestrator.planner`.

## Testing

- PlanningDecision: unique IDs, UTC-aware creation, frozen fields,
  default empty steps, per-instance list storage, and defensive copying
  of caller input.
- Planner: ABC cannot be instantiated; SimplePlanner preserves goal,
  returns empty steps, and creates independent decisions.
- Orchestrator: direct delegation to an injected recording Planner and
  exact missing-Planner error.
- Runtime: Builder injects SimplePlanner on repeated runtime builds.
- Regression: existing handle, reason, and AgentLoop tests remain green.

## Boundary Check

No LLM Planner, Task/TaskStep creation, TaskService integration,
automatic plan execution, Scheduler, Retry, Reflection, Multi-Agent,
or unbounded loop behavior is introduced.
