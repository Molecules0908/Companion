import asyncio
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
import tempfile
from time import perf_counter
from typing import Any
import wave

from services.asr.base import (
    ASRAudioError,
    ASRInferenceError,
    ASRModelLoadError,
    ASRResult,
)
from services.asr.model_config import FUNASR_MODEL_CONFIG
from services.model_manager import ASRModelManager


def _torch_cuda_available() -> bool:
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())


def resolve_device(
    configured_device: str,
    *,
    cuda_available: Callable[[], bool] = _torch_cuda_available,
) -> str:
    if configured_device == "cpu":
        return "cpu"
    available = cuda_available()
    if configured_device == "auto":
        return "cuda:0" if available else "cpu"
    if configured_device == "cuda:0":
        if not available:
            raise ASRModelLoadError("CUDA device cuda:0 is unavailable")
        return configured_device
    raise ASRModelLoadError(f"Unsupported ASR device: {configured_device}")


def _official_model_factory(**kwargs: Any) -> Any:
    try:
        from funasr import AutoModel
    except ImportError as error:
        raise ASRModelLoadError(
            "FunASR provider is not installed; install the 'funasr' dependency group"
        ) from error
    return AutoModel(**kwargs)


class FunASRService:
    def __init__(
        self,
        *,
        device: str,
        model_factory: Callable[..., Any] = _official_model_factory,
        cuda_available: Callable[[], bool] = _torch_cuda_available,
        temp_directory: Path | None = None,
        model_manager: ASRModelManager | None = None,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        self.device = resolve_device(device, cuda_available=cuda_available)
        self._temp_directory = temp_directory
        self._inference_lock = asyncio.Lock()
        self._clock = clock
        self.model_manager = model_manager or ASRModelManager()
        self._model_factory = model_factory
        try:
            self._model = self.model_manager.provision(
                loader=self._load_model,
                warmup=self._warmup_model,
            )
        except ASRModelLoadError:
            raise
        except Exception as error:
            raise ASRModelLoadError(
                f"FunASR model loading failed: {type(error).__name__}"
            ) from error

    async def transcribe(self, audio: bytes) -> ASRResult:
        if not audio:
            raise ASRAudioError("Audio payload is empty")
        audio_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix=self._detect_audio_suffix(audio),
                dir=self._temp_directory,
                delete=False,
            ) as audio_file:
                audio_file.write(audio)
                audio_path = Path(audio_file.name)
            async with self._inference_lock:
                inference_started = self._clock()
                result = await asyncio.to_thread(
                    self._model.generate,
                    input=str(audio_path),
                    batch_size_s=300,
                )
                self.model_manager.record_inference_time(
                    (self._clock() - inference_started) * 1_000
                )
            text = self._extract_text(result)
            return {"text": text}
        except (ASRAudioError, ASRInferenceError):
            raise
        except ValueError as error:
            raise ASRAudioError("Unsupported or invalid audio format") from error
        except Exception as error:
            raise ASRInferenceError(
                f"FunASR inference failed: {type(error).__name__}"
            ) from error
        finally:
            if audio_path is not None:
                audio_path.unlink(missing_ok=True)

    def get_diagnostics(self) -> dict[str, str | bool | float]:
        return self.model_manager.get_diagnostics()

    def _load_model(
        self,
        *,
        model_name: str,
        cache_dir: Path,
        local_files_only: bool,
    ) -> Any:
        import os

        os.environ["MODELSCOPE_CACHE"] = str(cache_dir)

        return self._model_factory(
            model=model_name,
            model_revision=FUNASR_MODEL_CONFIG.asr_revision,
            vad_model=FUNASR_MODEL_CONFIG.vad_name,
            vad_model_revision=FUNASR_MODEL_CONFIG.vad_revision,
            punc_model=FUNASR_MODEL_CONFIG.punc_name,
            punc_model_revision=FUNASR_MODEL_CONFIG.punc_revision,
            device=self.device,
            disable_update=True,
            cache_dir=str(cache_dir),
            local_files_only=local_files_only,
        )

    def _warmup_model(self, model: Any) -> None:
        audio_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                dir=self._temp_directory,
                delete=False,
            ) as audio_file:
                audio_file.write(self._silent_wav())
                audio_path = Path(audio_file.name)
            model.generate(input=str(audio_path), batch_size_s=1)
        finally:
            if audio_path is not None:
                audio_path.unlink(missing_ok=True)

    @staticmethod
    def _silent_wav() -> bytes:
        output = BytesIO()
        with wave.open(output, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(16_000)
            wav_file.writeframes(b"\x00\x00" * 1_600)
        return output.getvalue()

    @staticmethod
    def _extract_text(result: Any) -> str:
        if not isinstance(result, list) or not result:
            raise ASRInferenceError("FunASR returned an invalid result")
        text = result[0].get("text") if isinstance(result[0], dict) else None
        if not isinstance(text, str):
            raise ASRInferenceError("FunASR returned an invalid result")
        return text.strip()

    @staticmethod
    def _detect_audio_suffix(audio: bytes) -> str:
        if audio.startswith(b"RIFF") and audio[8:12] == b"WAVE":
            return ".wav"
        if audio.startswith(b"\x1a\x45\xdf\xa3"):
            return ".webm"
        if audio.startswith(b"ID3") or audio[:2] in {
            b"\xff\xfb",
            b"\xff\xf3",
            b"\xff\xf2",
        }:
            return ".mp3"
        if audio.startswith(b"OggS"):
            return ".ogg"
        if len(audio) >= 12 and audio[4:8] == b"ftyp":
            return ".m4a"
        raise ASRAudioError("Unsupported or invalid audio format")
