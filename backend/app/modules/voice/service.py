from app.modules.voice.asr import ASRProvider
from app.modules.voice.state import AudioStatus, VoiceState
from app.modules.voice.tts import TTSProvider


class VoiceService:
    """Coordinate voice state, speech recognition, and speech synthesis."""

    def __init__(
        self,
        state: VoiceState,
        asr: ASRProvider,
        tts: TTSProvider,
    ):
        self.state = state
        self.asr = asr
        self.tts = tts

    def get_state(
        self,
    ) -> VoiceState:
        return self.state

    def start_listening(
        self,
    ) -> None:
        self.state.is_listening = True
        self.state.current_audio_status = AudioStatus.LISTENING

    def stop_listening(
        self,
    ) -> None:
        self.state.is_listening = False
        self.state.current_audio_status = AudioStatus.IDLE

    def transcribe(
        self,
        audio: bytes,
    ) -> str:
        self.state.is_listening = False
        self.state.current_audio_status = AudioStatus.PROCESSING

        try:
            return self.asr.transcribe(audio)
        finally:
            self.state.current_audio_status = AudioStatus.IDLE

    def synthesize(
        self,
        text: str,
    ) -> bytes:
        self.state.current_audio_status = AudioStatus.SPEAKING

        try:
            return self.tts.synthesize(text)
        finally:
            self.state.current_audio_status = AudioStatus.IDLE
