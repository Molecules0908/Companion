from dataclasses import dataclass


def _required_text(name: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be non-empty text")
    return value.strip()


@dataclass(frozen=True, kw_only=True, slots=True)
class VoiceReference:
    """Lightweight reference to a Voice capability."""

    voice_id: str
    provider: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "voice_id",
            _required_text("voice_id", self.voice_id),
        )
        object.__setattr__(
            self,
            "provider",
            _required_text("provider", self.provider),
        )


@dataclass(frozen=True, kw_only=True, slots=True)
class AvatarReference:
    """Lightweight reference to an Avatar capability."""

    avatar_id: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "avatar_id",
            _required_text("avatar_id", self.avatar_id),
        )
