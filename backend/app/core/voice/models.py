from dataclasses import dataclass, field
from datetime import UTC, datetime
from math import isfinite
from types import MappingProxyType
from typing import Any, Mapping
from uuid import uuid4


_CONFIDENCE_ERROR = "Voice confidence must be between 0.0 and 1.0"


def _normalized(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if not isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be between 0.0 and 1.0")
    return result


def _required_text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty text")
    return value.strip()


def _freeze_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("style_config keys must be text")
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item) for item in value)
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError("style_config must contain JSON-compatible values")


def _thaw_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _thaw_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_thaw_json(item) for item in value]
    return value


@dataclass(frozen=True, kw_only=True, slots=True)
class VoiceProfile:
    voice_id: str
    name: str
    provider_type: str
    language: str
    speaker_id: str | None = None
    style_config: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("voice_id", "name", "provider_type", "language"):
            object.__setattr__(self, name, _required_text(name, getattr(self, name)))
        if self.speaker_id is not None:
            object.__setattr__(self, "speaker_id", _required_text("speaker_id", self.speaker_id))
        if not isinstance(self.style_config, Mapping):
            raise TypeError("style_config must be a mapping")
        object.__setattr__(self, "style_config", _freeze_json(self.style_config))

    @classmethod
    def default(cls) -> "VoiceProfile":
        return cls(
            voice_id="default",
            name="Companion",
            provider_type="mock",
            language="zh-CN",
            style_config={"tone": "warm"},
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "voice_id": self.voice_id,
            "name": self.name,
            "provider_type": self.provider_type,
            "language": self.language,
            "speaker_id": self.speaker_id,
            "style_config": _thaw_json(self.style_config),
        }


@dataclass(frozen=True, kw_only=True, slots=True)
class VoiceStyle:
    speaking_rate: float = 0.5
    pitch: float = 0.5
    emotion_strength: float = 0.5
    tone: str = "neutral"

    def __post_init__(self) -> None:
        for name in ("speaking_rate", "pitch", "emotion_strength"):
            object.__setattr__(self, name, _normalized(name, getattr(self, name)))
        object.__setattr__(self, "tone", _required_text("tone", self.tone))

    def to_dict(self) -> dict[str, Any]:
        return {
            "speaking_rate": self.speaking_rate,
            "pitch": self.pitch,
            "emotion_strength": self.emotion_strength,
            "tone": self.tone,
        }


@dataclass(frozen=True, kw_only=True, slots=True)
class VoiceContext:
    profile: VoiceProfile
    style: VoiceStyle

    def to_dict(self) -> dict[str, Any]:
        return {"profile": self.profile.to_dict(), "style": self.style.to_dict()}


@dataclass(frozen=True, kw_only=True, slots=True)
class AudioResult:
    audio: bytes
    media_type: str
    provider_type: str

    def __post_init__(self) -> None:
        if not isinstance(self.audio, bytes) or not self.audio:
            raise ValueError("audio must be non-empty bytes")
        object.__setattr__(self, "media_type", _required_text("media_type", self.media_type))
        object.__setattr__(self, "provider_type", _required_text("provider_type", self.provider_type))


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
