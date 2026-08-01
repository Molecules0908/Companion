from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.observability import logger
from services.asr.base import ASRAudioError, ASRInferenceError, ASRModelLoadError
from services.asr.runtime import asr_runtime


router = APIRouter()
MAX_AUDIO_BYTES = asr_runtime.settings.max_audio_bytes


async def _read_audio(audio: UploadFile) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await audio.read(1024 * 1024):
        total += len(chunk)
        if total > MAX_AUDIO_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"Audio payload exceeds {MAX_AUDIO_BYTES} bytes",
            )
        chunks.append(chunk)
    return b"".join(chunks)


@router.post("/asr")
async def transcribe(audio: Annotated[UploadFile, File()]) -> dict[str, str]:
    logger.info("voice_asr_requested")
    if not audio.content_type or not audio.content_type.startswith("audio/"):
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported audio content type: {audio.content_type or 'unknown'}",
        )
    try:
        return await asr_runtime.transcribe(await _read_audio(audio))
    except ASRAudioError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ASRModelLoadError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ASRInferenceError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
