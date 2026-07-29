# v0.37 Voice Interaction Pipeline Foundation Design

## Goal

Connect the existing Voice Foundation to ChatService and establish one
explicit request pipeline:

```text
Audio -> Text -> Agent -> Text -> Audio
```

The pipeline reuses the existing VoiceService and v0.28 Provider contracts.
It does not introduce a Voice API, persistent voice session, or a second
Agent lifecycle.

## Compatible Voice Models

The v0.28 fields remain intact.

`SpeechInput` keeps:

- `input_id`
- `audio`
- `created_at`

It adds:

- `user_id: str = "default"`
- `format: str = "unknown"`

Its read-only `audio_id` property returns `input_id`. It does not create a
second UUID.

`SpeechRecognitionResult` remains unchanged:

- `result_id`
- `input_id`
- `text`
- `confidence`
- `created_at`

`SpeechOutput` keeps:

- `output_id`
- `text`
- `audio`
- `created_at`

Its read-only `audio_id` property returns `output_id`. It does not create a
second UUID.

All three models remain frozen, keyword-only snapshots with UUID4 identifiers
and UTC-aware timestamps.

## Provider Contracts

The v0.28 Core Protocols remain:

```python
SpeechRecognitionProvider.recognize(
    speech_input: SpeechInput,
) -> SpeechRecognitionResult

TextToSpeechProvider.speak(
    text: str,
) -> SpeechOutput
```

Legacy `transcribe(audio)` and `synthesize(text)` methods remain compatibility
adapters. The Core Protocol is not renamed to `synthesize`.

## MockSpeechProvider

A new `MockSpeechProvider` exists alongside the existing
`MockVoiceProvider`. It supports:

- configured recognition text
- configured confidence
- configured TTS audio bytes
- configured recognition exception
- configured speech exception
- recording received SpeechInput snapshots
- recording received TTS text

It implements `recognize()` and `speak()`, plus the compatibility
`transcribe()` and `synthesize()` methods. It performs no real ASR or TTS.

## VoiceService Extension

The existing VoiceService gains the optional constructor dependency:

```python
chat_service: ChatService | None = None
```

It adds:

```python
async def interact(
    speech_input: SpeechInput,
    conversation_id: str | None = None,
) -> SpeechOutput
```

The exact flow is:

```text
SpeechInput
    -> SpeechRecognitionProvider.recognize()
    -> SpeechRecognitionResult.text
    -> ChatService.chat(
           user_id=speech_input.user_id,
           message=recognition.text,
           conversation_id=conversation_id,
       )
    -> ChatResult.reply
    -> TextToSpeechProvider.speak()
    -> SpeechOutput
```

The implementation shares VoiceService's existing recognition and speech
state-management helpers. It does not duplicate the Provider selection or
legacy adapter logic.

If `chat_service` is absent, `interact()` raises:

```text
RuntimeError("ChatService is not configured")
```

## Failure Semantics

Failures are transparent and stage ordered:

- ASR failure propagates unchanged; ChatService and TTS are not called.
- ChatService failure propagates unchanged; TTS is not called.
- TTS failure propagates unchanged after ChatService has completed.
- No fallback or fabricated SpeechOutput is produced.

VoiceState returns to its existing idle state according to the existing
recognize/speak lifecycle guarantees.

## State and Persistence Boundary

VoiceService does not retain:

- conversation ID
- user session
- audio history
- recognition history

The caller explicitly supplies a conversation ID for a continuing voice
conversation. Audio, conversation metadata, and Voice state are not persisted.

VoiceService depends on ChatService only at the module layer. It does not
access AgentLoop, MemoryStore, ConversationStore, LLM, Runtime, or SQLite.

## Assembly Boundary

This version does not modify Builder, Runtime, Container, or API. There is no
Voice API or hardware gateway that owns an audio request lifecycle yet.
Tests construct VoiceService with an explicitly injected ChatService.

## Testing Strategy

TDD coverage includes:

- SpeechInput compatibility defaults and `audio_id` alias.
- SpeechOutput `audio_id` alias.
- Existing v0.28 model and Provider tests.
- MockSpeechProvider configured outputs, recordings, and exceptions.
- ASR -> Chat -> TTS ordering.
- explicit user ID and conversation ID forwarding.
- missing ChatService error.
- ASR, ChatService, and TTS stage failure behavior.
- VoiceService retaining no conversation or request state.
- a complete VoiceService/ChatService interaction path.
- full backend and frontend regression.

## Non-Goals

This version does not implement:

- streaming
- WebSocket transport
- wake words
- speaker recognition
- voice cloning
- audio emotion analysis
- Voice API or hardware integration
- persistent voice sessions
