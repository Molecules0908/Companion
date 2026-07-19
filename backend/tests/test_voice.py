import pytest

from app.modules.voice.asr import ASRProvider, MockASR
from app.modules.voice.provider import VoiceProvider
from app.modules.voice.service import VoiceService
from app.modules.voice.state import AudioStatus, VoiceState
from app.modules.voice.tts import TTSProvider, MockTTS


def make_state() -> VoiceState:
    return VoiceState(
        is_listening=False,
        current_audio_status=AudioStatus.IDLE,
    )


def test_audio_status_values():
    assert [status.value for status in AudioStatus] == [
        "idle",
        "listening",
        "processing",
        "speaking",
    ]


def test_voice_state_tracks_listening_and_audio_status():
    state = VoiceState(
        is_listening=True,
        current_audio_status=AudioStatus.LISTENING,
    )

    assert state.is_listening is True
    assert state.current_audio_status is AudioStatus.LISTENING


def test_mock_asr_returns_configured_transcript():
    asr = MockASR(transcript="hello companion")

    assert asr.transcribe(b"audio") == "hello companion"


def test_mock_tts_encodes_text_as_utf8():
    tts = MockTTS()

    assert tts.synthesize("你好") == "你好".encode("utf-8")


def test_voice_service_starts_and_stops_listening():
    state = make_state()
    service = VoiceService(state, MockASR(), MockTTS())

    service.start_listening()

    assert state.is_listening is True
    assert state.current_audio_status is AudioStatus.LISTENING

    service.stop_listening()

    assert state.is_listening is False
    assert state.current_audio_status is AudioStatus.IDLE


def test_voice_service_coordinates_asr_and_restores_idle():
    state = make_state()

    class RecordingASR(ASRProvider):
        def transcribe(self, audio: bytes) -> str:
            assert audio == b"audio"
            assert state.is_listening is False
            assert state.current_audio_status is AudioStatus.PROCESSING
            return "transcript"

    service = VoiceService(state, RecordingASR(), MockTTS())
    service.start_listening()

    result = service.transcribe(b"audio")

    assert result == "transcript"
    assert state.is_listening is False
    assert state.current_audio_status is AudioStatus.IDLE


def test_voice_service_coordinates_tts_and_restores_idle():
    state = make_state()

    class RecordingTTS(TTSProvider):
        def synthesize(self, text: str) -> bytes:
            assert text == "reply"
            assert state.current_audio_status is AudioStatus.SPEAKING
            return b"speech"

    service = VoiceService(state, MockASR(), RecordingTTS())

    result = service.synthesize("reply")

    assert result == b"speech"
    assert state.current_audio_status is AudioStatus.IDLE


@pytest.mark.parametrize("operation", ["transcribe", "synthesize"])
def test_voice_service_restores_idle_when_adapter_raises(operation: str):
    state = make_state()
    error = RuntimeError(f"{operation} failed")

    class FailingASR(ASRProvider):
        def transcribe(self, audio: bytes) -> str:
            raise error

    class FailingTTS(TTSProvider):
        def synthesize(self, text: str) -> bytes:
            raise error

    service = VoiceService(state, FailingASR(), FailingTTS())

    if operation == "transcribe":
        service.start_listening()

    with pytest.raises(RuntimeError) as exc_info:
        if operation == "transcribe":
            service.transcribe(b"audio")
        else:
            service.synthesize("reply")

    assert exc_info.value is error
    assert state.current_audio_status is AudioStatus.IDLE

    if operation == "transcribe":
        assert state.is_listening is False


def test_voice_provider_delegates_voice_operations():
    state = make_state()
    service = VoiceService(
        state,
        MockASR(transcript="heard"),
        MockTTS(),
    )
    provider = VoiceProvider(service)

    provider.start_listening()
    assert provider.get_state().is_listening is True

    assert provider.transcribe(b"audio") == "heard"
    assert provider.synthesize("reply") == b"reply"

    provider.start_listening()
    provider.stop_listening()
    assert provider.get_state().current_audio_status is AudioStatus.IDLE
