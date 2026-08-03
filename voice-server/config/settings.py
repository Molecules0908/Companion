from dataclasses import dataclass
import os

from services.asr.base import ASRConfigurationError


SUPPORTED_ASR_PROVIDERS = frozenset({"mock", "funasr"})
SUPPORTED_ASR_DEVICES = frozenset({"auto", "cpu", "cuda:0"})


@dataclass(frozen=True, slots=True)
class ASRSettings:
    provider: str = "mock"
    device: str = "auto"
    max_audio_bytes: int = 25 * 1024 * 1024
    allow_download: bool = True

    def __post_init__(self) -> None:
        if self.provider not in SUPPORTED_ASR_PROVIDERS:
            raise ASRConfigurationError(
                f"Unsupported ASR provider: {self.provider}"
            )
        if self.device not in SUPPORTED_ASR_DEVICES:
            raise ASRConfigurationError(f"Unsupported ASR device: {self.device}")
        if not isinstance(self.max_audio_bytes, int) or self.max_audio_bytes <= 0:
            raise ASRConfigurationError("ASR maximum audio size must be positive")

    @classmethod
    def from_environment(cls) -> "ASRSettings":
        return cls(
            provider=os.getenv("COMPANION_ASR_PROVIDER", "mock").strip().lower(),
            device=os.getenv("COMPANION_ASR_DEVICE", "auto").strip().lower(),
            max_audio_bytes=_read_max_audio_bytes(),
            allow_download=_read_allow_download(),
        )


def _read_max_audio_bytes() -> int:
    value = os.getenv("COMPANION_ASR_MAX_AUDIO_BYTES", str(25 * 1024 * 1024))
    try:
        return int(value)
    except ValueError as error:
        raise ASRConfigurationError(
            "COMPANION_ASR_MAX_AUDIO_BYTES must be an integer"
        ) from error


def _read_allow_download() -> bool:
    value = os.getenv("COMPANION_ASR_ALLOW_DOWNLOAD", "true").strip().lower()
    if value in {"true", "1"}:
        return True
    if value in {"false", "0"}:
        return False
    raise ASRConfigurationError(
        "COMPANION_ASR_ALLOW_DOWNLOAD must be true, false, 1, or 0"
    )
