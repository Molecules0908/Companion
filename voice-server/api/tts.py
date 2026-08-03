from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, StringConstraints

from services.tts import MockTTSProvider, TTSProvider
from app.observability import logger


router = APIRouter()
service: TTSProvider = MockTTSProvider()


def get_tts_provider() -> TTSProvider:
    return service


class TTSRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


@router.post("/tts", response_class=Response)
async def synthesize(
    request: TTSRequest,
    provider: TTSProvider = Depends(get_tts_provider),
) -> Response:
    logger.info("voice_tts_requested")
    return Response(
        content=await provider.synthesize(request.text),
        media_type="audio/wav",
    )
