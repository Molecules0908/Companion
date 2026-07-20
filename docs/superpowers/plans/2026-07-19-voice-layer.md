# Voice Layer v0.1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a synchronous, mock-backed Voice Layer that tracks listening/audio state and exposes ASR and TTS operations through Service and Provider layers.

**Architecture:** The package follows the existing state-to-service-to-provider pattern. Abstract ASR and TTS dependencies are constructor-injected into `VoiceService`; deterministic mocks provide v0.1 behavior, and `VoiceProvider` delegates the Runtime-facing API without changing Runtime itself.

**Tech Stack:** Python 3.12, dataclasses, `enum.Enum`, `abc.ABC`, pytest, uv

---

### Task 1: Specify the complete Voice Layer behavior

**Files:**
- Create: `backend/tests/test_voice.py`

- [ ] **Step 1: Write the failing tests**

Create tests that import the future public classes and verify: exact enum values; explicit state fields; configurable MockASR output; UTF-8 MockTTS output; listening transitions; processing/speaking transitions observed by recording implementations; restoration to idle after success and exceptions; and provider delegation.

Use concrete recording providers derived from `ASRProvider` and `TTSProvider`. Their methods record the service state seen during delegation so tests verify coordination rather than implementation details.

- [ ] **Step 2: Run the Voice tests to verify RED**

Run: `uv run pytest tests/test_voice.py -v`

Expected: collection error with `ModuleNotFoundError: No module named 'app.modules.voice'`, proving the new layer does not exist yet.

### Task 2: Implement state and mock speech adapters

**Files:**
- Create: `backend/app/modules/voice/state.py`
- Create: `backend/app/modules/voice/asr.py`
- Create: `backend/app/modules/voice/tts.py`

- [ ] **Step 1: Define state types**

Implement `AudioStatus(str, Enum)` with `IDLE`, `LISTENING`, `PROCESSING`, and `SPEAKING` members whose values are the corresponding lowercase strings. Implement `VoiceState` as a dataclass with `is_listening: bool` and `current_audio_status: AudioStatus`.

- [ ] **Step 2: Define ASR abstraction and mock**

Implement abstract `ASRProvider.transcribe(audio: bytes) -> str`. Implement `MockASR`, accepting `transcript: str = "mock transcript"` and returning that value from `transcribe`.

- [ ] **Step 3: Define TTS abstraction and mock**

Implement abstract `TTSProvider.synthesize(text: str) -> bytes`. Implement `MockTTS.synthesize` by returning `text.encode("utf-8")`.

- [ ] **Step 4: Run focused adapter/state tests**

Run: `uv run pytest tests/test_voice.py -v`

Expected: imports advance past state/adapter modules; service/provider imports remain missing until Task 3.

### Task 3: Implement VoiceService coordination

**Files:**
- Create: `backend/app/modules/voice/service.py`
- Test: `backend/tests/test_voice.py`

- [ ] **Step 1: Add the minimal service implementation**

Constructor parameters are `state: VoiceState`, `asr: ASRProvider`, and `tts: TTSProvider`. Implement:

- `get_state() -> VoiceState`
- `start_listening() -> None`: set listening true and status listening.
- `stop_listening() -> None`: set listening false and status idle.
- `transcribe(audio: bytes) -> str`: set listening false and status processing; return ASR output; restore status idle in `finally`.
- `synthesize(text: str) -> bytes`: set status speaking; return TTS output; restore status idle in `finally`.

- [ ] **Step 2: Run service tests**

Run: `uv run pytest tests/test_voice.py -v`

Expected: service behavior passes; provider import or delegation remains missing until Task 4.

### Task 4: Implement Runtime-facing provider and package exports

**Files:**
- Create: `backend/app/modules/voice/provider.py`
- Create: `backend/app/modules/voice/__init__.py`
- Test: `backend/tests/test_voice.py`

- [ ] **Step 1: Implement provider delegation**

Construct `VoiceProvider` with `service: VoiceService`. Delegate `get_state`, `start_listening`, `stop_listening`, `transcribe`, and `synthesize`, preserving all service signatures and return values.

- [ ] **Step 2: Export the public API**

Import and expose `AudioStatus`, `VoiceState`, `ASRProvider`, `MockASR`, `TTSProvider`, `MockTTS`, `VoiceService`, and `VoiceProvider` from the package initializer.

- [ ] **Step 3: Run Voice tests to verify GREEN**

Run: `uv run pytest tests/test_voice.py -v`

Expected: all tests in `tests/test_voice.py` pass.

### Task 5: Verify scope and regression safety

**Files:**
- Inspect: all Git changes

- [ ] **Step 1: Run the complete backend suite**

Run from `backend/`: `uv run pytest`

Expected: exit code 0 with no failed tests.

- [ ] **Step 2: Check formatting and change scope**

Run from repository root: `git diff --check` and `git status --short`.

Expected: no whitespace errors; implementation changes are restricted to `backend/app/modules/voice/`, `backend/tests/test_voice.py`, and this plan document. Existing memory, personality, emotion, runtime, orchestrator, and test files remain unchanged.
