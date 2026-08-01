from typing import Annotated

from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, StringConstraints

from services.tts_service import MockTTSService
from app.observability import logger


router = APIRouter()
service = MockTTSService()


class TTSRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


@router.post("/tts", response_class=Response)
async def synthesize(request: TTSRequest) -> Response:
    logger.info("voice_tts_requested")
    return Response(
        content=await service.synthesize(request.text),
        media_type="audio/wav",
    )
