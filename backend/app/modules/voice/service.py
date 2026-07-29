from app.core.voice.models import (
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
)
from app.core.voice.provider import (
    SpeechRecognitionProvider,
    TextToSpeechProvider,
)
from app.modules.voice.asr import ASRProvider
from app.modules.voice.state import AudioStatus, VoiceState
from app.modules.voice.tts import TTSProvider
from app.modules.conversation.chat import ChatService


class VoiceService:
    """Coordinate voice state, speech recognition, and speech synthesis."""

    def __init__(
        self,
        state: VoiceState | None = None,
        asr: ASRProvider | None = None,
        tts: TTSProvider | None = None,
        *,
        speech_recognition_provider: SpeechRecognitionProvider | None = None,
        text_to_speech_provider: TextToSpeechProvider | None = None,
        chat_service: ChatService | None = None,
    ):
        self.state = state or VoiceState(
            is_listening=False,
            current_audio_status=AudioStatus.IDLE,
        )
        self.asr = asr
        self.tts = tts
        self.speech_recognition_provider = speech_recognition_provider
        self.text_to_speech_provider = text_to_speech_provider
        self.chat_service = chat_service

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
        return self.recognize(audio).text

    def synthesize(
        self,
        text: str,
    ) -> bytes:
        return self.speak(text).audio

    def recognize(
        self,
        audio: bytes,
    ) -> SpeechRecognitionResult:
        return self._recognize_input(
            SpeechInput(audio=audio)
        )

    def _recognize_input(
        self,
        speech_input: SpeechInput,
    ) -> SpeechRecognitionResult:
        self.state.is_listening = False
        self.state.current_audio_status = AudioStatus.PROCESSING

        try:
            if self.speech_recognition_provider is not None:
                return self.speech_recognition_provider.recognize(speech_input)
            if self.asr is None:
                raise RuntimeError(
                    "SpeechRecognitionProvider is not configured"
                )
            return SpeechRecognitionResult(
                input_id=speech_input.input_id,
                text=self.asr.transcribe(speech_input.audio),
                confidence=1.0,
            )
        finally:
            self.state.current_audio_status = AudioStatus.IDLE

    async def interact(
        self,
        speech_input: SpeechInput,
        conversation_id: str | None = None,
    ) -> SpeechOutput:
        if self.chat_service is None:
            raise RuntimeError(
                "ChatService is not configured"
            )

        recognition = self._recognize_input(speech_input)
        chat_result = await self.chat_service.chat(
            user_id=speech_input.user_id,
            message=recognition.text,
            conversation_id=conversation_id,
        )
        return self.speak(chat_result.reply)

    def speak(
        self,
        text: str,
    ) -> SpeechOutput:
        self.state.current_audio_status = AudioStatus.SPEAKING

        try:
            if self.text_to_speech_provider is not None:
                return self.text_to_speech_provider.speak(text)
            if self.tts is None:
                raise RuntimeError("TextToSpeechProvider is not configured")
            return SpeechOutput(
                text=text,
                audio=self.tts.synthesize(text),
            )
        finally:
            self.state.current_audio_status = AudioStatus.IDLE
