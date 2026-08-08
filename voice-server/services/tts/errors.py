class TTSError(RuntimeError):
    """Base error for Voice Server synthesis failures."""


class TTSConfigurationError(TTSError):
    """Raised when TTS provider configuration is invalid."""


class TTSModelLoadError(TTSError):
    """Raised when the configured real model cannot be loaded."""


class TTSSpeakerError(TTSError):
    """Raised when an SFT speaker is missing or unsupported."""


class TTSSynthesisError(TTSError):
    """Raised when real synthesis fails."""


class TTSAudioEncodingError(TTSError):
    """Raised when model output cannot be encoded as WAV."""
