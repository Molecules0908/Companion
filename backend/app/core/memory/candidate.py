from dataclasses import dataclass


MEMORY_CATEGORIES = frozenset(
    {
        "profile",
        "preference",
        "interest",
    }
)


@dataclass(frozen=True, kw_only=True)
class MemoryCandidate:
    """An immutable explicit fact proposed for persistence."""

    key: str
    value: str
    category: str

    def __post_init__(self) -> None:
        for field_name in ("key", "value"):
            if not getattr(self, field_name).strip():
                raise ValueError(
                    "MemoryCandidate "
                    f"{field_name} must not be blank"
                )
        if self.category not in MEMORY_CATEGORIES:
            raise ValueError(
                "Unsupported memory category: "
                f"{self.category}"
            )
