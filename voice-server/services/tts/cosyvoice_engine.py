from io import BytesIO
from pathlib import Path
import struct
from typing import Any, Callable
import wave

from config.settings import TTSSettings
from services.tts.errors import (
    TTSAudioEncodingError,
    TTSModelLoadError,
    TTSSpeakerError,
    TTSSynthesisError,
)


class CosyVoiceSFTEngine:
    """SFT-only adapter around one process-scoped CosyVoice AutoModel."""

    def __init__(self, model: Any, *, device: str) -> None:
        self.model = model
        self.device = device
        self.sample_rate = getattr(model, "sample_rate", None)
        if not isinstance(self.sample_rate, int) or self.sample_rate <= 0:
            raise TTSModelLoadError("CosyVoice model has an invalid sample rate")

    def synthesize(
        self,
        text: str,
        speaker_id: str,
    ) -> bytes:
        speakers = self._available_speakers()
        if speaker_id not in speakers:
            raise TTSSpeakerError(
                f"CosyVoice SFT speaker is not available: {speaker_id}"
            )
        try:
            outputs = self.model.inference_sft(
                text,
                speaker_id,
                stream=False,
            )
            samples: list[float] = []
            for output in outputs:
                tensor = output["tts_speech"]
                samples.extend(
                    float(value)
                    for value in tensor.detach().cpu().flatten().tolist()
                )
        except TTSSpeakerError:
            raise
        except Exception as error:
            raise TTSSynthesisError("CosyVoice SFT inference failed") from error
        if not samples:
            raise TTSSynthesisError("CosyVoice SFT inference returned no audio")
        return _encode_pcm_wav(samples, self.sample_rate)

    def _available_speakers(self) -> tuple[str, ...]:
        try:
            return tuple(self.model.list_available_spks())
        except Exception as error:
            raise TTSModelLoadError(
                "CosyVoice model does not expose SFT speakers"
            ) from error


def resolve_tts_device(device: str, torch_module: Any | None = None) -> str:
    if device == "cpu":
        return "cpu"
    if torch_module is None:
        try:
            import torch as torch_module
        except ImportError as error:
            raise TTSModelLoadError("PyTorch is required for CosyVoice") from error
    cuda_available = bool(torch_module.cuda.is_available())
    if device == "cuda:0":
        if not cuda_available or torch_module.cuda.device_count() < 1:
            raise TTSModelLoadError("CUDA device cuda:0 is not available")
        return "cuda:0"
    return "cuda:0" if cuda_available else "cpu"


def create_cosyvoice_engine(
    settings: TTSSettings,
    *,
    auto_model_factory: Callable[..., Any] | None = None,
    torch_module: Any | None = None,
) -> CosyVoiceSFTEngine:
    model_path = Path(settings.model_path)  # type: ignore[arg-type]
    if not model_path.is_dir():
        raise TTSModelLoadError(
            f"CosyVoice model path does not exist: {model_path}"
        )
    device = resolve_tts_device(settings.device, torch_module)
    if auto_model_factory is None:
        try:
            from cosyvoice.cli.cosyvoice import AutoModel
        except ImportError as error:
            raise TTSModelLoadError(
                "CosyVoice runtime is not installed"
            ) from error
        auto_model_factory = AutoModel
    try:
        model = auto_model_factory(model_dir=str(model_path))
        engine = CosyVoiceSFTEngine(model, device=device)
        if settings.speaker_id not in engine._available_speakers():
            raise TTSSpeakerError(
                f"CosyVoice SFT speaker is not available: {settings.speaker_id}"
            )
        return engine
    except (TTSModelLoadError, TTSSpeakerError):
        raise
    except Exception as error:
        raise TTSModelLoadError("CosyVoice model loading failed") from error


def _encode_pcm_wav(samples: list[float], sample_rate: int) -> bytes:
    try:
        frames = b"".join(
            struct.pack(
                "<h",
                int(max(-1.0, min(1.0, sample)) * 32767),
            )
            for sample in samples
        )
        output = BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(frames)
        return output.getvalue()
    except Exception as error:
        raise TTSAudioEncodingError(
            "CosyVoice audio encoding failed"
        ) from error
