# v0.28 Voice Interaction Foundation Design

## Goal

Add a model-independent voice foundation built from immutable domain snapshots,
replaceable provider contracts, a coordinating service, deterministic mock
providers, and request-scoped context. Preserve the existing Voice v0.1 API
while introducing `recognize()` and `speak()` as the recommended v0.28 entry
points.

## Architecture

The dependency direction is:

```text
Voice domain models
        ↑
Provider Protocols
        ↑
VoiceService
```

`VoiceExecutionContext` is an independent request-lifecycle helper. It is not
bound by `VoiceService`, and it does not carry domain payloads or dependencies.

The implementation remains isolated from AgentLoop, AgentController, Runtime,
ChatService, Vision, Memory, and Companion.

## Core Domain Models

Create `app/core/voice/models.py`.

### SpeechInput

```python
@dataclass(frozen=True, kw_only=True)
class SpeechInput:
    audio: bytes
    input_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
```

`audio` is the immutable byte snapshot supplied for one recognition request.

### SpeechRecognitionResult

```python
@dataclass(frozen=True, kw_only=True)
class SpeechRecognitionResult:
    input_id: str
    text: str
    confidence: float
    result_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
```

Construction validates `0.0 <= confidence <= 1.0`. Invalid values raise:

```text
ValueError("Voice confidence must be between 0.0 and 1.0")
```

### SpeechOutput

```python
@dataclass(frozen=True, kw_only=True)
class SpeechOutput:
    text: str
    audio: bytes
    output_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
```

All three models use UUID4 string identifiers, UTC-aware default timestamps,
keyword-only construction, and frozen dataclass snapshots.

## Provider Contracts

Create `app/core/voice/provider.py`.

`SpeechRecognitionProvider` and `TextToSpeechProvider` are runtime-checkable
Protocols:

```python
class SpeechRecognitionProvider(Protocol):
    def recognize(self, speech_input: SpeechInput) -> SpeechRecognitionResult:
        ...


class TextToSpeechProvider(Protocol):
    def speak(self, text: str) -> SpeechOutput:
        ...
```

The protocols contain no references to concrete ASR/TTS engines, Runtime,
Agent, or persistence.

## Voice Service and Compatibility

Evolve the existing `app/modules/voice/service.py` without breaking its old
construction or methods.

The recommended API is:

```python
def recognize(self, audio: bytes) -> SpeechRecognitionResult
def speak(self, text: str) -> SpeechOutput
```

`recognize()` creates a `SpeechInput`, delegates to the configured
`SpeechRecognitionProvider`, and returns the provider result.

`speak()` delegates to the configured `TextToSpeechProvider`.

The existing methods remain available:

```python
def transcribe(self, audio: bytes) -> str
def synthesize(self, text: str) -> bytes
```

They act as compatibility adapters over the new result models while retaining
the existing `VoiceState` transitions and exception behavior. Existing
`start_listening()`, `stop_listening()`, `VoiceProvider`, `ASRProvider`,
`TTSProvider`, `MockASR`, and `MockTTS` callers continue to work.

To support both generations cleanly, legacy ASR/TTS objects are adapted to the
new provider result types inside the Voice module; no Agent, Chat, or Runtime
consumer is changed.

## Mock Voice Provider

Create `app/modules/voice/mock_provider.py`.

`MockVoiceProvider` implements both new Protocols:

```python
MockVoiceProvider(
    transcript: str = "mock transcript",
    confidence: float = 1.0,
)
```

Construction applies the same confidence validation and exact error text as
`SpeechRecognitionResult`.

`recognize(speech_input)` returns a new `SpeechRecognitionResult` whose
`input_id` matches the supplied input, with the configured transcript and
confidence.

`speak(text)` returns a new `SpeechOutput` with the original text and
`text.encode("utf-8")` audio.

Each call creates a fresh UUID and UTC timestamp. Business content remains
deterministic.

For compatibility, the mock also provides:

```python
transcribe(audio) -> configured transcript
synthesize(text) -> text.encode("utf-8")
```

It does not simulate real speech recognition or synthesis.

## Voice Execution Context

Create `app/core/voice/execution_context.py`.

```python
@dataclass(frozen=True, kw_only=True)
class VoiceExecutionContext:
    input_id: str | None = None
    output_id: str | None = None
```

Expose:

```python
bind_voice_execution_context(context)
get_voice_execution_context()
reset_voice_execution_context(token)
```

The implementation uses `ContextVar` and token reset. An unbound context
returns `None`, nested bindings restore the prior value, and independent async
tasks remain isolated.

The context never stores audio, text, recognition/output objects, providers,
services, Runtime, or AgentState. `VoiceService` does not bind it. A future
Voice API, mobile gateway, or robot gateway will own bind/try/finally/reset.

## Test Strategy

TDD coverage will be added for:

- Domain model UUIDs, UTC-aware timestamps, frozen behavior, field retention,
  and confidence validation.
- Provider Protocol conformance.
- `MockVoiceProvider` deterministic business values, fresh snapshots,
  input/result association, and legacy adapters.
- `VoiceService.recognize()` and `speak()` delegation and returned models.
- Preservation of legacy Voice state, `transcribe()`, `synthesize()`, and
  `VoiceProvider` behavior.
- Context default behavior, bind/reset, nested restoration, exception-safe
  reset by callers, and `asyncio.gather()` isolation.
- Full regression with `uv run pytest`.

## Error and Lifecycle Semantics

- Provider exceptions propagate unchanged.
- Existing Voice state transitions always restore `AudioStatus.IDLE`.
- Confidence outside the inclusive range raises the exact domain `ValueError`.
- No persistence or cross-component transaction is introduced.
- Context lifecycle is controlled only by an external request owner.

## Explicit Non-Goals

This stage does not implement streaming voice, wake words, voiceprints, emotion
recognition, real ASR/TTS engines, Whisper, FunASR, CosyVoice, GPT-SoVITS, API
routes, Agent integration, Chat integration, or Runtime assembly.

