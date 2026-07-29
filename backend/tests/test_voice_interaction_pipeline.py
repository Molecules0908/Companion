import pytest

from app.core.conversation import ChatResult
from app.core.voice import (
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
)
from app.modules.voice.service import VoiceService
from app.modules.voice.state import AudioStatus, VoiceState


class RecordingSpeechProvider:
    def __init__(
        self,
        events: list[object],
        *,
        recognize_error: Exception | None = None,
        speak_error: Exception | None = None,
    ) -> None:
        self.events = events
        self.recognize_error = recognize_error
        self.speak_error = speak_error
        self.inputs: list[SpeechInput] = []
        self.texts: list[str] = []

    def recognize(
        self,
        speech_input: SpeechInput,
    ) -> SpeechRecognitionResult:
        self.inputs.append(speech_input)
        self.events.append(("recognize", speech_input.input_id))
        if self.recognize_error is not None:
            raise self.recognize_error
        return SpeechRecognitionResult(
            input_id=speech_input.input_id,
            text="recognized message",
            confidence=0.9,
        )

    def speak(self, text: str) -> SpeechOutput:
        self.texts.append(text)
        self.events.append(("speak", text))
        if self.speak_error is not None:
            raise self.speak_error
        return SpeechOutput(
            text=text,
            audio=b"agent speech",
        )


class RecordingChatService:
    def __init__(
        self,
        events: list[object],
        *,
        error: Exception | None = None,
    ) -> None:
        self.events = events
        self.error = error
        self.calls: list[dict[str, str | None]] = []

    async def chat(
        self,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
    ) -> ChatResult:
        self.calls.append(
            {
                "user_id": user_id,
                "message": message,
                "conversation_id": conversation_id,
            }
        )
        self.events.append(
            ("chat", user_id, message, conversation_id)
        )
        if self.error is not None:
            raise self.error
        return ChatResult(
            reply="agent reply",
            conversation_id=(
                conversation_id or "generated-conversation"
            ),
        )


def make_service(
    provider,
    chat_service=None,
    state=None,
) -> VoiceService:
    return VoiceService(
        state=state,
        speech_recognition_provider=provider,
        text_to_speech_provider=provider,
        chat_service=chat_service,
    )


@pytest.mark.anyio
async def test_interact_runs_asr_chat_tts_in_order():
    events: list[object] = []
    provider = RecordingSpeechProvider(events)
    chat = RecordingChatService(events)
    service = make_service(provider, chat)
    speech_input = SpeechInput(
        audio=b"input audio",
        user_id="user-1",
        format="audio/wav",
    )

    output = await service.interact(
        speech_input,
        conversation_id="conversation-1",
    )

    assert provider.inputs == [speech_input]
    assert chat.calls == [
        {
            "user_id": "user-1",
            "message": "recognized message",
            "conversation_id": "conversation-1",
        }
    ]
    assert provider.texts == ["agent reply"]
    assert output.text == "agent reply"
    assert output.audio == b"agent speech"
    assert events == [
        ("recognize", speech_input.input_id),
        (
            "chat",
            "user-1",
            "recognized message",
            "conversation-1",
        ),
        ("speak", "agent reply"),
    ]


@pytest.mark.anyio
async def test_interact_requires_chat_service():
    service = VoiceService(
        speech_recognition_provider=RecordingSpeechProvider(
            []
        )
    )

    with pytest.raises(
        RuntimeError,
        match="^ChatService is not configured$",
    ):
        await service.interact(SpeechInput(audio=b"input"))


@pytest.mark.anyio
async def test_asr_failure_stops_chat_and_tts():
    events: list[object] = []
    error = RuntimeError("ASR failed")
    provider = RecordingSpeechProvider(
        events,
        recognize_error=error,
    )
    chat = RecordingChatService(events)
    service = make_service(provider, chat)

    with pytest.raises(RuntimeError) as exc_info:
        await service.interact(SpeechInput(audio=b"input"))

    assert exc_info.value is error
    assert chat.calls == []
    assert provider.texts == []
    assert events == [
        ("recognize", provider.inputs[0].input_id)
    ]


@pytest.mark.anyio
async def test_chat_failure_stops_tts():
    events: list[object] = []
    error = RuntimeError("Chat failed")
    provider = RecordingSpeechProvider(events)
    chat = RecordingChatService(events, error=error)
    service = make_service(provider, chat)

    with pytest.raises(RuntimeError) as exc_info:
        await service.interact(SpeechInput(audio=b"input"))

    assert exc_info.value is error
    assert provider.texts == []
    assert [event[0] for event in events] == [
        "recognize",
        "chat",
    ]


@pytest.mark.anyio
async def test_tts_failure_propagates_after_chat():
    events: list[object] = []
    error = RuntimeError("TTS failed")
    provider = RecordingSpeechProvider(
        events,
        speak_error=error,
    )
    chat = RecordingChatService(events)
    service = make_service(provider, chat)

    with pytest.raises(RuntimeError) as exc_info:
        await service.interact(SpeechInput(audio=b"input"))

    assert exc_info.value is error
    assert len(chat.calls) == 1
    assert [event[0] for event in events] == [
        "recognize",
        "chat",
        "speak",
    ]


@pytest.mark.anyio
async def test_interact_restores_voice_state_after_failure():
    events: list[object] = []
    state = VoiceState(
        is_listening=True,
        current_audio_status=AudioStatus.LISTENING,
    )
    provider = RecordingSpeechProvider(
        events,
        speak_error=RuntimeError("TTS failed"),
    )
    service = make_service(
        provider,
        RecordingChatService(events),
        state,
    )

    with pytest.raises(RuntimeError):
        await service.interact(SpeechInput(audio=b"input"))

    assert state.is_listening is False
    assert state.current_audio_status is AudioStatus.IDLE


@pytest.mark.anyio
async def test_interact_does_not_cache_conversation_state():
    events: list[object] = []
    provider = RecordingSpeechProvider(events)
    chat = RecordingChatService(events)
    service = make_service(provider, chat)

    await service.interact(
        SpeechInput(audio=b"first", user_id="user-1"),
        conversation_id="conversation-1",
    )
    await service.interact(
        SpeechInput(audio=b"second", user_id="user-2"),
        conversation_id="conversation-2",
    )

    assert [
        call["conversation_id"]
        for call in chat.calls
    ] == ["conversation-1", "conversation-2"]
    assert not hasattr(service, "conversation_id")
    assert not hasattr(service, "user_id")
    assert not hasattr(service, "audio_history")
