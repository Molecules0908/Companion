# v0.19 Plan Execution Bridge Design

## Goal

Convert explicit PlanningDecision steps into persisted TaskStep
snapshots without adding automatic planning or execution behavior.

## Architecture

```text
Planner -> PlanningDecision -> PlanTaskBridge -> TaskService
                                               -> TaskStore
                                               -> SQLiteTaskStore
```

PlanTaskBridge receives only TaskService. It does not depend on Planner,
Orchestrator, Runtime, SQLite, Tool, or infrastructure.

## Conversion

`create_steps_from_plan(task_id, decision)` enumerates the decision's
steps from one and calls TaskService.create_step for each unmodified
title. It returns the persisted TaskStep values in the same order.

The Bridge does not mutate, filter, deduplicate, reorder, or normalize
the PlanningDecision. Empty steps return a new empty list and make no
TaskService call. TaskService remains responsible for UUIDs, PENDING
status, parent validation, and persistence.

## Failure Behavior

Creation is sequential and has no Bridge-managed transaction. If the
Nth Service call fails, the exception propagates unchanged and the
first N-1 persisted steps remain. Rollback, batch APIs, and transaction
coordination are out of scope.

## Orchestrator

ConversationOrchestrator accepts optional PlanTaskBridge. Its explicit
`create_plan_steps(task_id, goal)` first calls the existing `plan(goal)`.
This preserves the exact missing-Planner error. It then requires the
Bridge or raises `RuntimeError("PlanTaskBridge is not configured")`,
and delegates the task ID and decision.

Existing handle, reason, and plan implementations remain unchanged.

## Builder

Builder creates PlanTaskBridge from the existing single TaskService.
The same Service instance is shared by Task tools, Orchestrator task
access, and the Bridge. No additional Store or Service is created.

## Testing

- Bridge unit tests record Service calls and verify conversion order,
  one-based order, returned persisted values, empty plans, unchanged
  decisions, duplicate/empty titles, and partial persistence semantics.
- Orchestrator tests verify plan-before-bridge order, exact parameter
  delegation, missing Planner, and missing Bridge.
- SQLite integration uses a deterministic test Planner and verifies
  goal-to-decision-to-Bridge-to-persisted-Step flow, including recovery
  through a second SQLiteTaskStore.
- Builder tests verify Bridge configuration and TaskService object
  identity across Orchestrator, Bridge, and Task tools.
- Final gate is `uv run pytest`.

## Boundaries

AgentLoop, AgentController, Runtime, AgentContext, Memory, EventBus,
ToolExecutor, TaskService, and TaskStep are not modified. No automatic
execution, Scheduler, Worker, Queue, Retry, Reflection, LLM Planner,
Step execution, rollback, or transaction API is introduced.
