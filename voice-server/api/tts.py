import asyncio
from functools import lru_cache
import os
from pathlib import Path
import shutil
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from services.tts import TTSProvider
from services.tts.runtime import TTSRuntime
from app.observability import logger
from managers.voice_manager import VoiceManager
from providers.cosyvoice_provider import (
    DEFAULT_VOICES_DIR,
    CosyVoiceProvider,
)


router = APIRouter()
tts_runtime = TTSRuntime.from_environment()
voice_manager = VoiceManager(DEFAULT_VOICES_DIR)
PREVIEW_TEXT = "你好，我是你的AI伙伴，很高兴认识你。"
_preview_locks: dict[str, asyncio.Lock] = {}


def get_tts_provider() -> TTSProvider:
    return tts_runtime.get_provider()


class VoiceProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    voice_id: str | None = None
    name: str | None = None
    provider_type: str | None = None
    language: str | None = None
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
    voice_id: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1)
    ] | None = None
    voice_profile: VoiceProfileRequest | None = None
    voice_style: VoiceStyleRequest | None = None


@lru_cache(maxsize=1)
def get_zero_shot_provider() -> CosyVoiceProvider:
    model_dir = Path(
        os.getenv(
            "COMPANION_COSYVOICE_MODEL_DIR",
            "D:/Projects/AI/Models/CosyVoice2-0.5B",
        )
    )
    return CosyVoiceProvider(model_dir)


@router.get("/voices")
async def list_voices() -> list[dict[str, str]]:
    return voice_manager.list_voices()


@router.get("/voices/{voice_id}/preview")
async def get_voice_preview(voice_id: str) -> FileResponse:
    try:
        voice = voice_manager.get_voice(voice_id)
        preview_path = voice_manager.get_preview_path(voice_id)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(status_code=404, detail="Voice not found") from error
    if preview_path is not None:
        return FileResponse(preview_path, media_type="audio/wav")

    lock = _preview_locks.setdefault(voice_id, asyncio.Lock())
    async with lock:
        preview_path = voice_manager.get_preview_path(voice_id)
        if preview_path is None:
            generated_path = await asyncio.to_thread(
                get_zero_shot_provider().generate,
                PREVIEW_TEXT,
                voice_id=voice_id,
            )
            preview_target = (
                Path(voice["prompt_audio"]).parent / "preview.wav"
            ).resolve()
            await asyncio.to_thread(
                _atomic_copy_preview,
                Path(generated_path),
                preview_target,
            )
            preview_path = str(preview_target)
    return FileResponse(preview_path, media_type="audio/wav")


def _atomic_copy_preview(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
    try:
        shutil.copyfile(source, temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)


@router.post("/tts", response_class=Response)
async def synthesize(
    request: TTSRequest,
    provider: TTSProvider = Depends(get_tts_provider),
) -> Response:
    logger.info("voice_tts_requested")
    if request.voice_id is not None:
        audio_path = await asyncio.to_thread(
            get_zero_shot_provider().generate,
            request.text,
            voice_id=request.voice_id,
        )
        return JSONResponse(content={"audio_path": audio_path})
    result = await provider.synthesize(
        request.text,
        request.voice_profile.model_dump() if request.voice_profile else None,
        request.voice_style.model_dump() if request.voice_style else None,
    )
    return Response(
        content=result.audio,
        media_type=result.media_type,
    )
