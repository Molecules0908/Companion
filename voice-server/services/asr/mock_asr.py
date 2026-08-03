from services.asr.base import ASRAudioError, ASRResult


class MockASRService:
    async def transcribe(self, audio: bytes) -> ASRResult:
        if not audio:
            raise ASRAudioError("Audio payload is empty")
        return {"text": "mock voice input"}
