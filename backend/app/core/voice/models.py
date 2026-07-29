from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


_CONFIDENCE_ERROR = "Voice confidence must be between 0.0 and 1.0"


@dataclass(frozen=True, kw_only=True)
class SpeechInput:
    audio: bytes
    user_id: str = "default"
    format: str = "unknown"
    input_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def audio_id(self) -> str:
        return self.input_id


@dataclass(frozen=True, kw_only=True)
class SpeechRecognitionResult:
    input_id: str
    text: str
    confidence: float
    result_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(_CONFIDENCE_ERROR)


@dataclass(frozen=True, kw_only=True)
class SpeechOutput:
    text: str
    audio: bytes
    output_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def audio_id(self) -> str:
        return self.output_id
