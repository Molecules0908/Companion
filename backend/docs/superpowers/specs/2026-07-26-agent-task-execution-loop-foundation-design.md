# v0.22 Agent Task Execution Loop Foundation Design

## Goal

Add one explicit task-level coordination layer that runs a Task's
existing Steps through ActionResolver and ExecutionEngine.

## Architecture

```text
TaskService.get_task(task_id)
        |
TaskService.list_steps(task_id)
        |
stable sort by TaskStep.order
        |
ActionResolver.resolve(step)
        |
ExecutionRequest
        |
ExecutionEngine.execute(request)
        |
list[TaskExecution]
```

TaskExecutionLoop depends only on TaskService, ActionResolver, and
ExecutionEngine. It does not access Runtime, Orchestrator, AgentLoop,
AgentController, SQLiteStore, ToolProvider, ToolExecutor, or Tool.

## TaskExecutionLoop

`TaskExecutionLoop.run(task_id)` is asynchronous and returns a newly
allocated `list[TaskExecution]`.

It first calls `TaskService.get_task(task_id)` to validate the Task,
then calls `TaskService.list_steps(task_id)`. Steps are sorted with
Python's stable sort using only `step.order`, so equal-order Steps retain
the order supplied by TaskService.

For every Step, the Loop resolves an ActionDecision and constructs a
new ExecutionRequest from the decision's `step_id`, `tool_name`, and
`arguments`. ExecutionRequest performs its own shallow defensive copy.
The Loop then delegates execution exclusively to ExecutionEngine and
appends the returned TaskExecution in execution order.

An empty Step collection returns a new empty list. Every `run` processes
all current Steps again and creates new execution history; existing
execution records are neither queried nor used to skip work.

## State Boundaries

The Loop reads the Task and TaskSteps but never changes them. It does
not update TaskStep status, complete the Task, modify ActionDecision, or
call TaskService execution persistence APIs directly. ExecutionEngine
continues to own each individual TaskExecution lifecycle.

## Failure Semantics

- ActionResolver exceptions propagate unchanged and stop subsequent
  Steps. Earlier execution records remain persisted.
- A FAILED TaskExecution returned by ExecutionEngine is appended to the
  result, then the Loop stops and returns all executions accumulated so
  far.
- Exceptions raised by ExecutionEngine propagate unchanged and stop
  subsequent Steps.
- Missing Tasks propagate the exact TaskService `KeyError` before Step
  listing or action resolution.
- No rollback, retry, recovery, or automatic repair is attempted.

## Orchestrator and Builder

ConversationOrchestrator gains an optional `task_execution_loop`
reference and does not call it from `handle`, `reason`, `plan`,
`create_plan_steps`, or `resolve_action`.

Builder creates one TaskExecutionLoop from the already constructed
TaskService, ActionResolver, and ExecutionEngine, then injects it into
the Orchestrator. No second Store, SQLiteStore, TaskService, Registry,
ToolProvider, ActionResolver, or ExecutionEngine is created.

## Testing

- Task validation occurs before Step listing.
- Empty Steps return a new empty list without resolver or engine calls.
- Steps execute by stable `order`, including equal-order stability.
- ExecutionRequest fields and defensive argument isolation are correct.
- Multiple COMPLETED executions are returned in execution order.
- Existing execution history does not suppress a new run.
- FAILED execution is included and stops later Steps.
- Resolver and Engine exceptions preserve identity and stop later Steps.
- Missing Task errors propagate.
- Task and TaskStep snapshots remain unchanged.
- Builder exposes the Loop and reuses the exact dependency instances.

## Scope

This phase adds no Scheduler, Worker, Queue, Retry, Recovery,
Reflection, automatic task discovery, or Multi-Agent behavior. Existing
v0.20 and v0.21 uncommitted changes remain the implementation baseline
and are not reset, restored, cleaned, or overwritten.
