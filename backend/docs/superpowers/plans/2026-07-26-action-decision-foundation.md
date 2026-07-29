# Action Decision Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Map explicit TaskStep titles to immutable Tool action decisions without execution.

**Architecture:** Core Action owns its model, error, ABC, and deterministic mapping implementation. Orchestrator exposes explicit delegation, and Builder injects an empty resolver without coupling it to other systems.

**Tech Stack:** Python 3.12 dataclasses and ABC, pytest

---

## File Map

- Create `app/core/action/models.py`.
- Create `app/core/action/resolver.py`.
- Create `app/core/action/simple.py`.
- Create `app/core/action/__init__.py`.
- Modify `app/core/orchestrator/orchestrator.py` only for optional
  resolver injection and resolve_action.
- Modify `app/core/runtime/builder.py` only to instantiate and inject.
- Create `tests/test_action_decision.py`.
- Create `tests/test_action_resolver.py`.
- Create `tests/test_orchestrator_action.py`.
- Create `tests/test_runtime_action.py`.

### Task 1: Action model and Resolver RED/GREEN

- [ ] Write model tests for UUID, UTC, frozen fields, and defensive
  argument copying.
- [ ] Write Resolver tests for abstractness, exact matching, distinct
  decisions, outer and inner mapping isolation, returned argument
  isolation, unchanged Step, and exact missing error.
- [ ] Run tests; expect missing Action package.
- [ ] Implement model, LookupError subclass, ABC, deterministic resolver,
  and package exports.
- [ ] Re-run; expect GREEN.

### Task 2: Orchestrator RED/GREEN

- [ ] Write recording Resolver tests for exact Step forwarding, result
  identity, and exact missing-Resolver error.
- [ ] Run; expect constructor/method failures.
- [ ] Add optional resolver and resolve_action without editing existing
  method bodies.
- [ ] Run Action and existing Orchestrator tests; expect GREEN.

### Task 3: Builder RED/GREEN

- [ ] Write Runtime test requiring a SimpleActionResolver with empty
  rules and default unknown-Step failure.
- [ ] Run; expect resolver absent.
- [ ] Construct and inject SimpleActionResolver() without Registry,
  Planner, or Engine inputs.
- [ ] Re-run Runtime tests; expect GREEN.

### Task 4: Verification

- [ ] Run focused Action, Orchestrator, Runtime, Planning, Engine,
  AgentLoop, and Tool tests.
- [ ] Run `uv run pytest`.
- [ ] Run `git diff --check`.
- [ ] Compare phase edits against the recorded dirty v0.20 baseline and
  confirm only Action, Orchestrator, Builder, tests, and docs were added.
- [ ] Confirm no inference, automatic execution, scheduling, queueing,
  retry, reflection, or Multi-Agent behavior.

## Risks

- Shallow-copying only the outer rules map would leave arguments shared;
  each arguments dict must also be copied.
- Returning internal rule arguments would allow decisions to mutate the
  resolver; ActionDecision must copy again.
- Reading ToolRegistry would violate deterministic isolation.
- Existing dirty v0.20 edits must not be reset, restored, or cleaned.
