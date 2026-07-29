# v0.37 Voice Interaction Pipeline Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the existing VoiceService with a request-local Audio-to-Agent-to-Audio interaction pipeline while preserving every v0.28 Voice contract.

**Architecture:** SpeechInput gains compatible user and format metadata while retaining audio bytes and its original ID. A configurable MockSpeechProvider verifies both Provider interfaces. VoiceService receives an optional ChatService and explicitly coordinates recognition, chat, and speech without storing session state.

**Tech Stack:** Python 3.12, frozen dataclasses, typing Protocol, async pytest, existing ChatService

---

### Task 1: Compatible Voice Model Metadata

**Files:**
- Modify: `backend/app/core/voice/models.py`
- Modify: `backend/tests/test_voice_models.py`

- [ ] **Step 1: Write failing compatibility tests**

Assert `SpeechInput(audio=b"...")` defaults to user `"default"` and format
`"unknown"`. Assert explicit values survive. Assert `audio_id == input_id`,
`SpeechOutput.audio_id == output_id`, and assigning either property fails.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_voice_models.py -q --tb=short
```

Expected: new fields and aliases are missing.

- [ ] **Step 3: Implement compatible fields and aliases**

Add defaulted `user_id` and `format` fields after `audio`. Add read-only
properties returning the existing IDs. Do not add UUID fields or alter
SpeechRecognitionResult.

- [ ] **Step 4: Verify GREEN**

Run the Task 1 command and expect all model tests to pass.

### Task 2: MockSpeechProvider

**Files:**
- Create: `backend/app/modules/voice/mock_speech_provider.py`
- Modify: `backend/app/modules/voice/__init__.py`
- Create: `backend/tests/test_mock_speech_provider.py`

- [ ] **Step 1: Write failing Provider tests**

Cover both runtime-checkable Protocols, configured transcript/confidence/audio,
input and text recording, fresh result/output IDs, recognize and speak
exceptions, and legacy transcribe/synthesize behavior.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_mock_speech_provider.py -q --tb=short
```

Expected: module import fails.

- [ ] **Step 3: Implement the deterministic mock**

Implement `MockSpeechProvider` with constructor values:

```python
transcript="mock transcript"
confidence=1.0
speech_audio=b"mock speech"
recognize_error=None
speak_error=None
```

Validate confidence with the existing Voice error text, record calls, preserve
SpeechInput association, and propagate configured errors unchanged.

- [ ] **Step 4: Verify GREEN**

Run the Task 2 command and expect all tests to pass.

### Task 3: VoiceService Interaction Pipeline

**Files:**
- Modify: `backend/app/modules/voice/service.py`
- Create: `backend/tests/test_voice_interaction_pipeline.py`

- [ ] **Step 1: Write failing successful-pipeline tests**

Create recording ASR/TTS and Chat fakes. Assert exact event order
`recognize -> chat -> speak`, user ID and recognized text forwarding,
conversation ID forwarding, reply forwarding to TTS, and returned
SpeechOutput identity.

- [ ] **Step 2: Verify RED**

```powershell
uv run pytest tests/test_voice_interaction_pipeline.py -q --tb=short
```

Expected: VoiceService rejects `chat_service` or lacks `interact()`.

- [ ] **Step 3: Implement minimal pipeline**

Add the optional ChatService constructor dependency and async `interact()`.
Refactor recognition into a private helper accepting SpeechInput so both
`recognize(audio)` and `interact(speech_input)` reuse Provider selection and
state restoration. Keep `speak()` as the TTS path.

- [ ] **Step 4: Verify successful pipeline GREEN**

Run the Task 3 command and expect successful-path tests to pass.

### Task 4: Pipeline Failure Semantics and Statelessness

**Files:**
- Modify: `backend/tests/test_voice_interaction_pipeline.py`
- Modify: `backend/app/modules/voice/service.py` only if a failing test requires it

- [ ] **Step 1: Add failing stage tests**

Cover exact missing-ChatService RuntimeError; ASR failure with no later calls;
Chat failure with no TTS call; TTS failure after Chat; unchanged exception
identity; state reset; two calls with different conversation IDs; and absence
of conversation/session cache attributes.

- [ ] **Step 2: Verify RED**

Run the Task 3 pytest command and confirm the unimplemented semantics fail for
the intended reasons.

- [ ] **Step 3: Implement minimal failure behavior**

Use normal exception propagation and stage ordering. Do not catch Provider or
Chat errors and do not assign request metadata to VoiceService.

- [ ] **Step 4: Verify GREEN**

Run the Task 3 pytest command and expect all pipeline tests to pass.

### Task 5: Compatibility and Complete Regression

**Files:**
- Test only; no planned production modifications

- [ ] **Step 1: Run all Voice tests**

```powershell
uv run pytest tests/test_voice_models.py tests/test_voice_foundation.py tests/test_voice_execution_context.py tests/test_mock_speech_provider.py tests/test_voice_interaction_pipeline.py -q --tb=short
```

Expected: all v0.28 and v0.37 Voice tests pass.

- [ ] **Step 2: Run complete backend tests**

```powershell
uv run pytest -q --tb=short
```

Expected: all tests pass; the optional real GLM test may skip without an API
key.

- [ ] **Step 3: Run frontend regression and build**

From `frontend`:

```powershell
npm test -- --run
npm run build
```

Expected: all frontend tests pass and Vite production build succeeds.

- [ ] **Step 4: Review architecture boundaries**

Confirm no changes to Builder, Runtime, Container, API, AgentLoop,
MemoryStore, ConversationStore, LLM, or frontend production code. Confirm
VoiceService stores no conversation ID, user session, or audio history.
