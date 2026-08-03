from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from services.tts import MockTTSProvider, TTSProvider
from app.observability import logger


router = APIRouter()
service: TTSProvider = MockTTSProvider()


def get_tts_provider() -> TTSProvider:
    return service


class VoiceProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    voice_id: str
    name: str
    provider_type: str
    language: str
    speaker_id: str | None = None
    style_config: dict = Field(default_factory=dict)


class VoiceStyleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    speaking_rate: float = Field(0.5, ge=0.0, le=1.0)
    pitch: float = Field(0.5, ge=0.0, le=1.0)
    emotion_strength: float = Field(0.5, ge=0.0, le=1.0)
    tone: str = "neutral"


class TTSRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    voice_profile: VoiceProfileRequest | None = None
    voice_style: VoiceStyleRequest | None = None


@router.post("/tts", response_class=Response)
async def synthesize(
    request: TTSRequest,
    provider: TTSProvider = Depends(get_tts_provider),
) -> Response:
    logger.info("voice_tts_requested")
    return Response(
        content=await provider.synthesize(
            request.text,
            request.voice_profile.model_dump() if request.voice_profile else None,
            request.voice_style.model_dump() if request.voice_style else None,
        ),
        media_type="audio/wav",
    )
