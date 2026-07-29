# Voice Interaction Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add immutable speech snapshots, replaceable recognition/synthesis contracts, request-scoped voice context, a deterministic mock, and recommended VoiceService APIs without breaking the existing Voice v0.1 API.

**Architecture:** Domain models and provider Protocols live in `app/core/voice`. The module-layer `VoiceService` coordinates providers and preserves legacy stateful adapters. `VoiceExecutionContext` remains independent and is bound only by future request owners.

**Tech Stack:** Python 3.12, frozen dataclasses, `typing.Protocol`, `contextvars.ContextVar`, pytest, asyncio.

---

## File Map

- Create `app/core/voice/models.py`: immutable voice input/result/output snapshots.
- Create `app/core/voice/provider.py`: recognition and synthesis Protocols.
- Create `app/core/voice/execution_context.py`: request-scoped ContextVar API.
- Create `app/core/voice/__init__.py`: public Voice Core exports.
- Create `app/modules/voice/mock_provider.py`: deterministic dual-provider mock and legacy methods.
- Modify `app/modules/voice/service.py`: recommended APIs plus legacy-compatible construction and state behavior.
- Modify `app/modules/voice/__init__.py`: export the new mock without removing legacy exports.
- Create `tests/test_voice_models.py`: domain model tests.
- Create `tests/test_voice_execution_context.py`: ContextVar lifecycle and concurrency tests.
- Create `tests/test_voice_foundation.py`: Provider, mock, service, and compatibility tests.
- Preserve `tests/test_voice.py`: existing v0.1 regression contract.

### Task 1: Voice Domain Snapshots

**Files:**
- Create: `tests/test_voice_models.py`
- Create: `app/core/voice/models.py`
- Create: `app/core/voice/__init__.py`

- [ ] **Step 1: Write failing model tests**

Test UUID4 parsing, UTC-aware defaults, frozen assignment failures, byte/text
retention, input/result association, and confidence values at `0.0` and `1.0`.
Parametrize invalid confidence with `-0.01` and `1.01`, expecting:

```python
ValueError("Voice confidence must be between 0.0 and 1.0")
```

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_voice_models.py -q
```

Expected: collection fails because `app.core.voice` does not exist.

- [ ] **Step 3: Add the minimal frozen models**

Implement:

```python
SpeechInput(audio, input_id=uuid4 string, created_at=UTC now)
SpeechRecognitionResult(input_id, text, confidence, result_id, created_at)
SpeechOutput(text, audio, output_id, created_at)
```

Use `__post_init__` only for the exact confidence range validation.

- [ ] **Step 4: Verify GREEN**

Run:

```powershell
uv run pytest tests/test_voice_models.py -q
```

Expected: all model tests pass.

### Task 2: Voice Execution Context

**Files:**
- Create: `tests/test_voice_execution_context.py`
- Create: `app/core/voice/execution_context.py`
- Modify: `app/core/voice/__init__.py`

- [ ] **Step 1: Write failing ContextVar tests**

Cover:

```python
get_voice_execution_context() is None
token = bind_voice_execution_context(context)
reset_voice_execution_context(token)
```

Assert frozen fields, nested binding restoration, and two
`asyncio.gather()` branches each retaining their own input/output IDs.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_voice_execution_context.py -q
```

Expected: import failure for the missing context module.

- [ ] **Step 3: Implement the minimal ContextVar API**

Use:

```python
ContextVar[VoiceExecutionContext | None](..., default=None)
```

`bind` returns a token, `get` returns the current value, and `reset` delegates
to the ContextVar token reset operation.

- [ ] **Step 4: Verify GREEN**

Run:

```powershell
uv run pytest tests/test_voice_execution_context.py -q
```

Expected: all context tests pass.

### Task 3: Provider Protocols and Mock

**Files:**
- Create: `tests/test_voice_foundation.py`
- Create: `app/core/voice/provider.py`
- Create: `app/modules/voice/mock_provider.py`
- Modify: `app/core/voice/__init__.py`
- Modify: `app/modules/voice/__init__.py`

- [ ] **Step 1: Write failing Provider and mock tests**

Assert structural Protocol conformance and:

```python
provider.recognize(speech_input)
provider.speak("你好")
provider.transcribe(b"audio")
provider.synthesize("你好")
```

Verify association IDs, configured text/confidence, UTF-8 output, fresh result
and output IDs, UTC-aware timestamps, and exact invalid-confidence errors.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_voice_foundation.py -q
```

Expected: import failures for missing Protocols/mock.

- [ ] **Step 3: Implement Protocols and deterministic mock**

Define runtime-checkable `SpeechRecognitionProvider` and
`TextToSpeechProvider`. Implement `MockVoiceProvider` with new and legacy
methods, creating new domain snapshots for every recommended API call.

- [ ] **Step 4: Verify the Provider/mock slice**

Run the Provider/mock tests selected by `-k "protocol or mock"`.
Expected: selected tests pass while service tests remain unimplemented.

### Task 4: VoiceService Compatibility Migration

**Files:**
- Modify: `tests/test_voice_foundation.py`
- Modify: `app/modules/voice/service.py`
- Preserve: `tests/test_voice.py`

- [ ] **Step 1: Add failing service tests**

Cover recommended construction with new providers, `recognize(audio)` creating
one `SpeechInput`, `speak(text)` returning `SpeechOutput`, provider exception
propagation, and state restoration when an optional legacy `VoiceState` is
present.

Also retain legacy construction:

```python
VoiceService(state, MockASR(), MockTTS())
```

and its `transcribe()` / `synthesize()` behavior.

- [ ] **Step 2: Verify RED**

Run:

```powershell
uv run pytest tests/test_voice_foundation.py tests/test_voice.py -q
```

Expected: recommended service API tests fail because `recognize()` and
`speak()` are missing.

- [ ] **Step 3: Implement minimal dual-generation service**

Accept the established positional constructor and a new-provider construction
path without changing current callers. Adapt legacy ASR output to
`SpeechRecognitionResult` and legacy TTS bytes to `SpeechOutput`. Implement
legacy methods as compatibility adapters and retain state transition
`try/finally` behavior.

- [ ] **Step 4: Verify GREEN**

Run:

```powershell
uv run pytest tests/test_voice_models.py tests/test_voice_execution_context.py tests/test_voice_foundation.py tests/test_voice.py -q
```

Expected: all Voice tests pass.

### Task 5: Regression and Boundary Verification

**Files:**
- Review all v0.28 files and the pre-existing dirty worktree.

- [ ] **Step 1: Check formatting and diff scope**

Run:

```powershell
git diff --check
git status --short
```

Confirm no v0.28 edit touches AgentLoop, AgentController, Runtime, ChatService,
Vision, Memory, or Companion.

- [ ] **Step 2: Run the complete suite**

Run:

```powershell
uv run pytest
```

Expected: the full suite passes; only already-known third-party warnings may
remain.

- [ ] **Step 3: Report evidence**

List modified files, exact test totals, the Provider/Service/Domain/Context
architecture, ContextVar concurrency guarantees, compatibility behavior, and
the explicit boundary check.

