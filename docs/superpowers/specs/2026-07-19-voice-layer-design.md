# Voice Layer v0.1 Design

## Goal

Add an isolated Voice Layer to the backend that coordinates mock speech recognition and speech synthesis while following the project's existing State/Profile/Store -> Service -> Provider architecture.

The implementation must not modify the existing memory, personality, emotion, runtime, or orchestrator modules, nor any existing tests.

## Package Structure

The new package is `backend/app/modules/voice/` and contains:

- `__init__.py`: public exports for the Voice Layer.
- `state.py`: voice state and audio-status types.
- `asr.py`: ASR abstraction and mock implementation.
- `tts.py`: TTS abstraction and mock implementation.
- `service.py`: coordination of state, ASR, and TTS.
- `provider.py`: adapter exposed to Runtime consumers.

Tests are added only in `backend/tests/test_voice.py`.

## State Model

`AudioStatus` is a `str, Enum` with these exact values:

- `idle`
- `listening`
- `processing`
- `speaking`

`VoiceState` is a dataclass with:

- `is_listening: bool`
- `current_audio_status: AudioStatus`

Callers construct the initial state explicitly, matching the lightweight style of the existing emotion state model.

## ASR and TTS Interfaces

`ASRProvider` is an abstract base class with the synchronous method:

```python
def transcribe(self, audio: bytes) -> str
```

`MockASR` implements the interface with deterministic output. It accepts configurable transcript text at construction so tests and early Runtime consumers can control the result without a real Whisper dependency.

`TTSProvider` is an abstract base class with the synchronous method:

```python
def synthesize(self, text: str) -> bytes
```

`MockTTS` implements the interface deterministically by encoding the supplied text as UTF-8 bytes. No real speech model or external service is used.

## Service Behavior

`VoiceService` receives a `VoiceState`, `ASRProvider`, and `TTSProvider` through constructor injection.

It exposes:

- `get_state()` to return the current state.
- `start_listening()` to set `is_listening=True` and status `listening`.
- `stop_listening()` to set `is_listening=False` and status `idle`.
- `transcribe(audio)` to stop listening, set status `processing`, delegate to ASR, and restore status to `idle` even if ASR raises.
- `synthesize(text)` to set status `speaking`, delegate to TTS, and restore status to `idle` even if TTS raises.

The service owns all state transitions. ASR and TTS implementations remain stateless.

## Provider Behavior

`VoiceProvider` adapts `VoiceService` for future Runtime use without integrating it into Runtime v0.1. It delegates the public state, listening, transcription, and synthesis operations to the service. This keeps Runtime-facing code independent from concrete ASR and TTS implementations.

## Error Handling

ASR and TTS exceptions propagate to the caller unchanged. `VoiceService` uses `try/finally` so the audio status returns to `idle` after failed transcription or synthesis. Transcription also leaves `is_listening=False` once processing begins.

No retry, validation, streaming, persistence, or external I/O is added in v0.1.

## Testing

`tests/test_voice.py` covers:

- Exact `AudioStatus` values and `VoiceState` fields.
- Deterministic `MockASR` transcription.
- Deterministic `MockTTS` synthesis.
- Listening state transitions.
- ASR and TTS coordination and idle-state restoration.
- Idle-state restoration when ASR or TTS raises.
- `VoiceProvider` delegation through its public API.

Implementation follows red-green-refactor: the Voice tests are created and observed failing before production files are added. Completion requires a fresh successful run of `uv run pytest` from `backend/`.
