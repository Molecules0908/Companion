"""Minimal CosyVoice2 zero-shot provider used for local validation."""

from __future__ import annotations

from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
import struct
from threading import RLock
from typing import Any
from uuid import uuid4
import wave

from managers.voice_manager import VoiceManager


VOICE_SERVER_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = (VOICE_SERVER_ROOT / "output").resolve()
DEFAULT_VOICES_DIR = (VOICE_SERVER_ROOT / "voices").resolve()
_FRONTEND_LOADER_LOCK = RLock()


class CosyVoiceProvider:
    """Load one CosyVoice2 model and generate zero-shot PCM WAV audio."""

    def __init__(self, model_dir: str | Path) -> None:
        self.model_dir = Path(model_dir).expanduser().resolve()
        if not self.model_dir.is_dir():
            raise FileNotFoundError(
                f"CosyVoice2 model directory does not exist: {self.model_dir}"
            )
        self.voice_manager = VoiceManager(DEFAULT_VOICES_DIR)
        self._model = _load_auto_model(self.model_dir)

    def generate(
        self,
        text: str,
        prompt_audio: str | Path | None = None,
        prompt_text: str | None = None,
        voice_id: str = "default",
    ) -> str:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Generated text must be non-empty")
        if prompt_audio is None and prompt_text is None:
            voice = self.voice_manager.get_voice(voice_id)
            prompt_audio = voice["prompt_audio"]
            prompt_text = voice["prompt_text"]
        elif prompt_audio is None or prompt_text is None:
            raise ValueError(
                "prompt_audio and prompt_text must be provided together"
            )
        if not isinstance(prompt_text, str) or not prompt_text.strip():
            raise ValueError("Prompt text must be non-empty")
        prompt_path = Path(prompt_audio).expanduser().resolve()
        if not prompt_path.is_file():
            raise FileNotFoundError(
                f"CosyVoice prompt audio does not exist: {prompt_path}"
            )

        samples: list[float] = []
        with _use_soundfile_prompt_loader():
            outputs = self._model.inference_zero_shot(
                text.strip(),
                prompt_text.strip(),
                str(prompt_path),
                stream=False,
            )
            for output in outputs:
                tensor = output["tts_speech"]
                samples.extend(
                    float(value)
                    for value in tensor.detach().cpu().flatten().tolist()
                )
        if not samples:
            raise RuntimeError("CosyVoice2 returned no audio")

        sample_rate = getattr(self._model, "sample_rate", None)
        if not isinstance(sample_rate, int) or sample_rate <= 0:
            raise RuntimeError("CosyVoice2 returned an invalid sample rate")
        output_path = _create_output_path(voice_id)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(_encode_wav(samples, sample_rate))
        return str(output_path)


def _load_auto_model(model_dir: Path) -> Any:
    try:
        from cosyvoice.cli.cosyvoice import AutoModel
    except ImportError as error:
        raise RuntimeError(
            "CosyVoice is not importable; add the CosyVoice repository to PYTHONPATH"
        ) from error
    return AutoModel(model_dir=str(model_dir))


def _create_output_path(voice_id: str) -> Path:
    if (
        not isinstance(voice_id, str)
        or not voice_id
        or Path(voice_id).name != voice_id
        or "/" in voice_id
        or "\\" in voice_id
    ):
        raise ValueError(f"Invalid voice id: {voice_id!r}")
    voice_output_dir = (OUTPUT_ROOT / voice_id).resolve()
    if voice_output_dir.parent != OUTPUT_ROOT:
        raise ValueError(f"Invalid voice id: {voice_id!r}")
    return voice_output_dir / f"{uuid4().hex}.wav"


def _get_cosyvoice_frontend_module() -> Any:
    from cosyvoice.cli import frontend

    return frontend


@contextmanager
def _use_soundfile_prompt_loader():
    try:
        frontend_module = _get_cosyvoice_frontend_module()
    except ImportError:
        yield
        return

    with _FRONTEND_LOADER_LOCK:
        original_loader = frontend_module.load_wav
        frontend_module.load_wav = _load_wav_with_soundfile
        try:
            yield
        finally:
            frontend_module.load_wav = original_loader


def _load_wav_with_soundfile(
    wav_path: str | Path,
    target_sample_rate: int,
    minimum_sample_rate: int = 16000,
):
    import soundfile
    import torch
    from torchaudio.functional import resample

    audio, sample_rate = soundfile.read(
        str(wav_path), dtype="float32", always_2d=True
    )
    if sample_rate < minimum_sample_rate:
        raise ValueError(
            f"WAV sample rate {sample_rate} is below {minimum_sample_rate}"
        )
    speech = torch.from_numpy(audio.T).mean(dim=0, keepdim=True)
    if sample_rate != target_sample_rate:
        speech = resample(speech, sample_rate, target_sample_rate)
    return speech


def _encode_wav(samples: list[float], sample_rate: int) -> bytes:
    frames = b"".join(
        struct.pack("<h", round(max(-1.0, min(1.0, sample)) * 32767))
        for sample in samples
    )
    output = BytesIO()
    with wave.open(output, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(frames)
    return output.getvalue()
