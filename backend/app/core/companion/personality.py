from dataclasses import dataclass
from math import isfinite


def _validate_strength(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if not isfinite(result) or not 0 <= result <= 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return result


@dataclass(frozen=True, kw_only=True, slots=True)
class PersonalityTraits:
    warmth: float = 0.8
    humor: float = 0.4
    curiosity: float = 0.7
    patience: float = 0.8
    formality: float = 0.3

    def __post_init__(self) -> None:
        for name in ("warmth", "humor", "curiosity", "patience", "formality"):
            object.__setattr__(self, name, _validate_strength(name, getattr(self, name)))


@dataclass(frozen=True, kw_only=True, slots=True)
class SpeakingStyle:
    tone: str = "friendly"
    response_length: str = "medium"
    emoji_usage: str = "low"
    formality: float = 0.3

    def __post_init__(self) -> None:
        if not isinstance(self.tone, str) or not self.tone.strip():
            raise ValueError("tone must be non-empty text")
        if self.response_length not in {"short", "medium", "long"}:
            raise ValueError("response_length must be short, medium, or long")
        if self.emoji_usage not in {"none", "low", "medium", "high"}:
            raise ValueError("emoji_usage must be none, low, medium, or high")
        object.__setattr__(self, "tone", self.tone.strip())
        object.__setattr__(
            self,
            "formality",
            _validate_strength("formality", self.formality),
        )
