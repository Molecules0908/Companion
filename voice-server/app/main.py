import asyncio
from contextlib import asynccontextmanager
from contextlib import suppress

from fastapi import FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

from api.asr import router as asr_router
from api.characters import router as characters_router
from api.tts import router as tts_router
from api.tts import tts_runtime
from app.observability import get_service_diagnostics, logger
from services.asr.runtime import asr_runtime
from services.tts.errors import (
    TTSAudioEncodingError,
    TTSConfigurationError,
    TTSModelLoadError,
    TTSSpeakerError,
    TTSSynthesisError,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("voice_server_started")

    async def initialize_asr() -> None:
        if not await asyncio.to_thread(asr_runtime.initialize):
            logger.error("voice_asr_model_load_failed")

    initialization_task = asyncio.create_task(initialize_asr())

    async def initialize_tts() -> None:
        try:
            await asyncio.to_thread(tts_runtime.initialize)
        except Exception:
            logger.exception("voice_tts_provider_load_failed")

    tts_initialization_task = asyncio.create_task(initialize_tts())
    try:
        yield
    finally:
        if not initialization_task.done():
            initialization_task.cancel()
        if not tts_initialization_task.done():
            tts_initialization_task.cancel()
        with suppress(asyncio.CancelledError):
            await initialization_task
        with suppress(asyncio.CancelledError):
            await tts_initialization_task
        logger.info("voice_server_stopped")


app = FastAPI(title="Companion Voice Server", lifespan=lifespan)
app.include_router(asr_router)
app.include_router(tts_router)
app.include_router(characters_router)


@app.exception_handler(TTSSpeakerError)
async def handle_tts_speaker_error(
    _request: Request,
    error: TTSSpeakerError,
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(TTSConfigurationError)
@app.exception_handler(TTSModelLoadError)
async def handle_tts_unavailable(
    _request: Request,
    error: TTSConfigurationError | TTSModelLoadError,
) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})


@app.exception_handler(TTSSynthesisError)
@app.exception_handler(TTSAudioEncodingError)
async def handle_tts_failure(
    _request: Request,
    error: TTSSynthesisError | TTSAudioEncodingError,
) -> JSONResponse:
    return JSONResponse(status_code=500, content={"detail": str(error)})


@app.get("/health")
async def health() -> dict[str, str]:
    logger.info("voice_health_checked")
    return {
        "status": "ok",
        "service": "voice-server",
        "version": "0.64",
    }


@app.get("/diagnostics")
async def diagnostics() -> dict[str, str | int | float | bool]:
    return get_service_diagnostics()


@app.exception_handler(Exception)
async def handle_unexpected_error(_request: Request, error: Exception) -> JSONResponse:
    logger.error(
        "voice_request_failed error_type=%s",
        type(error).__name__,
    )
    return JSONResponse(status_code=500, content={"detail": "Voice request failed"})
