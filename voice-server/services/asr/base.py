from typing import Protocol, TypedDict


class ASRResult(TypedDict):
    text: str


class ASRError(RuntimeError):
    """Base error for ASR operations."""


class ASRConfigurationError(ASRError):
    """The ASR provider configuration is invalid."""


class ASRModelLoadError(ASRError):
    """The configured ASR model cannot be loaded."""


class ASRModelNotFoundError(ASRModelLoadError):
    """The configured ASR model is absent while downloads are disabled."""


class ASRAudioError(ASRError):
    """The submitted audio cannot be processed."""


class ASRInferenceError(ASRError):
    """The ASR model failed to recognize audio."""


class ASRService(Protocol):
    async def transcribe(self, audio: bytes) -> ASRResult: ...
