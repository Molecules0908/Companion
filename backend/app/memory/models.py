from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from math import isfinite
from types import MappingProxyType
from typing import Any
from uuid import uuid4

from app.memory.exceptions import (
    InvalidMemoryContentError,
    InvalidMemoryImportanceError,
    InvalidMemoryMetadataError,
    InvalidMemoryTypeError,
    MemoryValidationError,
)
from app.memory.types import MemoryType


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _freeze_metadata_value(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float):
        if not isfinite(value):
            raise InvalidMemoryMetadataError(
                "Memory metadata numbers must be finite"
            )
        return value
    if isinstance(value, Mapping):
        frozen: dict[str, Any] = {}
        for key, nested_value in value.items():
            if not isinstance(key, str):
                raise InvalidMemoryMetadataError(
                    "Memory metadata keys must be strings"
                )
            frozen[key] = _freeze_metadata_value(nested_value)
        return MappingProxyType(frozen)
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_metadata_value(item) for item in value)
    raise InvalidMemoryMetadataError(
        "Memory metadata must contain only JSON-compatible values"
    )


@dataclass(frozen=True, kw_only=True, slots=True)
class Memory:
    """An immutable snapshot of one Companion memory."""

    type: MemoryType
    content: str
    importance: float
    id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.type, MemoryType):
            raise InvalidMemoryTypeError(
                "Memory type must be a MemoryType"
            )
        if not isinstance(self.content, str) or not self.content.strip():
            raise InvalidMemoryContentError(
                "Memory content must be non-empty text"
            )
        if (
            isinstance(self.importance, bool)
            or not isinstance(self.importance, (int, float))
            or not isfinite(self.importance)
            or not 0 <= self.importance <= 1
        ):
            raise InvalidMemoryImportanceError(
                "Memory importance must be between 0 and 1"
            )
        if not isinstance(self.id, str) or not self.id.strip():
            raise MemoryValidationError("Memory id must be non-empty text")
        if not isinstance(self.created_at, datetime):
            raise MemoryValidationError("Memory created_at must be a datetime")
        if not isinstance(self.updated_at, datetime):
            raise MemoryValidationError("Memory updated_at must be a datetime")
        if self.created_at.tzinfo is None or self.updated_at.tzinfo is None:
            raise MemoryValidationError("Memory timestamps must be timezone-aware")
        if not isinstance(self.metadata, Mapping):
            raise InvalidMemoryMetadataError(
                "Memory metadata must be a mapping"
            )

        object.__setattr__(self, "importance", float(self.importance))
        object.__setattr__(self, "created_at", self.created_at.astimezone(UTC))
        object.__setattr__(self, "updated_at", self.updated_at.astimezone(UTC))
        object.__setattr__(self, "metadata", _freeze_metadata_value(self.metadata))

    @property
    def memory_id(self) -> str:
        """Compatibility view for the previous MemoryItem identifier."""

        return self.id

    @property
    def key(self) -> str:
        """Compatibility view for rule-extracted memory keys."""

        value = self.metadata.get("key", self.id)
        return value if isinstance(value, str) else self.id

    @property
    def value(self) -> str:
        """Compatibility view for the previous MemoryItem value."""

        return self.content

    @property
    def category(self) -> str:
        """Compatibility view for previous extraction categories."""

        value = self.metadata.get("category", self.type.value)
        return value if isinstance(value, str) else self.type.value
