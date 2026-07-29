# Vision Identity Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Register and identify immutable face identities through a replaceable Provider and independent SQLite Store.

**Architecture:** Vision Core owns models, Provider contract, and request ContextVar. FaceRecognitionService coordinates the Provider and Store Protocol without connecting to Runtime, Agent, or Chat.

**Tech Stack:** Python 3.12 dataclasses, Protocol, ContextVar, sqlite3/JSON, pytest/AnyIO

---

### Task 1: Core Models and Context RED/GREEN

- [ ] Add model and ContextVar lifecycle/concurrency tests.
- [ ] Run and verify missing Vision Core RED.
- [ ] Implement models, confidence validation, ContextVar helpers, and
  exports.
- [ ] Re-run and verify GREEN.

### Task 2: Provider RED/GREEN

- [ ] Add Protocol-compatible Mock tests for byte normalization and
  exact comparison.
- [ ] Run and verify missing Provider implementation RED.
- [ ] Implement VisionProvider Protocol and MockVisionProvider.
- [ ] Re-run and verify GREEN.

### Task 3: Store RED/GREEN

- [ ] Add SQLite save/get/cross-instance, tuple restore, stable order,
  and user isolation tests.
- [ ] Run and verify missing Store modules RED.
- [ ] Implement Protocol, schema, parameterized SQL, JSON conversion,
  and UTC restoration.
- [ ] Re-run and verify GREEN.

### Task 4: Service RED/GREEN

- [ ] Add programmable Fake Provider tests for register, empty, best,
  tie, threshold, and invalid confidence.
- [ ] Run and verify missing Service RED.
- [ ] Implement threshold validation and stable matching.
- [ ] Re-run and verify GREEN.

### Task 5: Settings and Verification

- [ ] Add VISION_DATABASE_PATH default/override/independence tests.
- [ ] Run RED, add Settings field and test isolation path, then run
  GREEN.
- [ ] Run focused Vision and existing architecture regression.
- [ ] Run `uv run pytest` and `git diff --check`.
- [ ] Confirm no Runtime, Builder, Chat, Agent, Memory, Task,
  Conversation, or Companion production integration.

## Risks

- Mutable list embeddings would break snapshot immutability.
- Using `>=` while updating the best match would violate first-tie wins.
- Clamping Provider output would hide a broken Provider.
- Binding ContextVar inside Service would leak without an owner reset.
- SQLite JSON restoration must explicitly return float tuples.
