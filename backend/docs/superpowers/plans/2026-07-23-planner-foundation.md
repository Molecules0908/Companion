# Planner Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a standalone Planner interface, immutable PlanningDecision model, SimplePlanner, and optional Orchestrator delegation.

**Architecture:** Core planning owns its model and ABC without application dependencies. ConversationOrchestrator optionally delegates explicit plan calls, while Builder injects SimplePlanner without changing Runtime or agent behavior.

**Tech Stack:** Python 3.12 dataclasses and ABC, pytest

---

## File Map

- Create `app/core/planning/__init__.py`: public exports.
- Create `app/core/planning/models.py`: PlanningDecision.
- Create `app/core/planning/planner.py`: Planner ABC.
- Create `app/core/planning/simple.py`: SimplePlanner.
- Modify `app/core/orchestrator/orchestrator.py`: optional injection and plan delegation only.
- Modify `app/core/runtime/builder.py`: inject SimplePlanner.
- Create `tests/test_planning_models.py`.
- Create `tests/test_planner.py`.
- Create `tests/test_orchestrator_planning.py`.
- Create `tests/test_runtime_planning.py`.

### Task 1: Planning core RED/GREEN

- [ ] Write PlanningDecision tests for UUID uniqueness, UTC-aware
  created_at, frozen assignment, empty defaults, separate instance
  lists, and defensive copying of input.
- [ ] Write Planner tests proving the ABC is not instantiable and
  SimplePlanner preserves goal, returns empty steps, and creates new
  decisions.
- [ ] Run both files; expect import failure.
- [ ] Implement the model with default factories and defensive copy.
- [ ] Implement Planner ABC and SimplePlanner, then export all types.
- [ ] Re-run both files; expect GREEN.

### Task 2: Orchestrator delegation RED/GREEN

- [ ] Write a recording Planner test proving `plan(goal)` delegates
  exactly once and returns the same PlanningDecision.
- [ ] Write missing-Planner test for exact RuntimeError message.
- [ ] Run the file; expect missing constructor parameter/method failures.
- [ ] Add optional Planner parameter, attribute, and synchronous method
  without editing handle or reason bodies.
- [ ] Run new planning tests and existing Orchestrator tests; expect
  GREEN.

### Task 3: Builder RED/GREEN

- [ ] Write tests that build two runtimes and assert each Orchestrator
  owns a usable, distinct SimplePlanner.
- [ ] Run the file; expect planner to be absent.
- [ ] Construct and inject SimplePlanner in Builder without modifying
  Runtime.
- [ ] Re-run Builder tests; expect GREEN.

### Task 4: Verification

- [ ] Run focused Planning, Orchestrator, Runtime, and AgentLoop tests.
- [ ] Run `uv run pytest` and require zero failures/errors.
- [ ] Run `git diff --check`.
- [ ] Confirm no diff in AgentLoop, AgentController, Runtime,
  AgentContext, Memory, EventBus, ToolExecutor, TaskService, or Task.
- [ ] Confirm planning imports do not reference Task, Tool, Runtime, or
  LLM and no automatic behavior was introduced.

## Test Strategy

Use separate test-first cycles for core types, Orchestrator delegation,
and Builder wiring. Existing tests provide regression evidence that
handle, reason, and AgentLoop behavior remain intact.

## Risks

- A normal list default would share state; use default_factory.
- default_factory alone does not protect caller-provided lists; copy in
  `__post_init__`.
- Adding Planner work to reason or handle would violate the phase;
  integration is only the explicit plan method.
- SimplePlanner must not imply decomposition through fixed steps.
