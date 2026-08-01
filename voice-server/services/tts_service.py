from io import BytesIO
import wave


class MockTTSService:
    async def synthesize(self, text: str) -> bytes:
        output = BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(1)
            wav.setframerate(8_000)
            wav.writeframes(b"\x80" * 80)
        return output.getvalue()
