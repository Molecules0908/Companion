from dataclasses import dataclass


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
}
_ACTIONS = {
    "none",
    "wave",
    "blink",
    "nod",
    "shake",
}


@dataclass(frozen=True, kw_only=True)
class AvatarState:
    status: str
    expression: str
    action: str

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

    @classmethod
    def default(cls) -> "AvatarState":
        return cls(
            status="idle",
            expression="neutral",
            action="none",
        )
