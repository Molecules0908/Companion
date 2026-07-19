from app.modules.voice.service import VoiceService
from app.modules.voice.state import VoiceState


class VoiceProvider:
    """Adapter between the Voice Layer and Runtime consumers."""

    def __init__(
        self,
        service: VoiceService,
    ):
        self.service = service

    def get_state(
        self,
    ) -> VoiceState:
        return self.service.get_state()

    def start_listening(
        self,
    ) -> None:
        self.service.start_listening()

    def stop_listening(
        self,
    ) -> None:
        self.service.stop_listening()

    def transcribe(
        self,
        audio: bytes,
    ) -> str:
        return self.service.transcribe(audio)

    def synthesize(
        self,
        text: str,
    ) -> bytes:
        return self.service.synthesize(text)
