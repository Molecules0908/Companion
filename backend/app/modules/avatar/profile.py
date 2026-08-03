from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True, slots=True)
class AvatarProfile:
    """Renderer-independent static Avatar asset definition."""

    avatar_id: str
    name: str
    avatar_type: str
    asset_reference: str
    expression_set: tuple[str, ...] = ()
    animation_set: tuple[str, ...] = ()
    companion_id: str | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "avatar_id",
            "name",
            "avatar_type",
            "asset_reference",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be non-empty text")
            object.__setattr__(self, field_name, value.strip())
        if self.companion_id is not None:
            if not isinstance(self.companion_id, str) or not self.companion_id.strip():
                raise ValueError("companion_id must be non-empty text or None")
            object.__setattr__(self, "companion_id", self.companion_id.strip())
        for field_name in ("expression_set", "animation_set"):
            values = tuple(getattr(self, field_name))
            if not all(isinstance(value, str) and value for value in values):
                raise ValueError(f"{field_name} must contain non-empty text")
            object.__setattr__(self, field_name, values)

