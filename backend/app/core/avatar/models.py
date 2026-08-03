from dataclasses import dataclass, field
from datetime import UTC, datetime


_STATUSES = {
    "idle",
    "listening",
    "thinking",
    "speaking",
    "sleeping",
}
_EXPRESSIONS = {
    "neutral",
    "happy",
    "sad",
    "concerned",
    "excited",
    "idle",
    "curious",
    "thinking",
    "surprised",
    "sleepy",
}
_ACTIONS = {
    "none",
    "wave",
    "blink",
    "nod",
    "shake",
    "talking",
    "listening",
    "thinking",
    "celebrating",
}
_VISIBILITIES = {"visible", "hidden"}


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class AvatarState:
    status: str
    expression: str
    action: str
    avatar_id: str = "default"
    visibility: str = "visible"
    updated_at: datetime = field(default_factory=_utc_now, compare=False)

    def __post_init__(self) -> None:
        if self.status not in _STATUSES:
            raise ValueError(
                f"Unsupported avatar status: {self.status}"
            )
        if self.expression not in _EXPRESSIONS:
            raise ValueError(
                "Unsupported avatar expression: "
                f"{self.expression}"
            )
        if self.action not in _ACTIONS:
            raise ValueError(
                f"Unsupported avatar action: {self.action}"
            )
        if not isinstance(self.avatar_id, str) or not self.avatar_id.strip():
            raise ValueError("avatar_id must be non-empty text")
        if self.visibility not in _VISIBILITIES:
            raise ValueError(f"Unsupported avatar visibility: {self.visibility}")
        if self.updated_at.tzinfo is None:
            raise ValueError("updated_at must be timezone-aware")
        object.__setattr__(self, "avatar_id", self.avatar_id.strip())
        object.__setattr__(self, "updated_at", self.updated_at.astimezone(UTC))

    @property
    def current_expression(self) -> str:
        return self.expression

    @property
    def current_animation(self) -> str:
        return self.action

    @classmethod
    def default(cls, *, avatar_id: str = "default") -> "AvatarState":
        return cls(
            status="idle",
            expression="neutral",
            action="none",
            avatar_id=avatar_id,
        )
