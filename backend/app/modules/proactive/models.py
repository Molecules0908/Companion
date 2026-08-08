from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
from types import MappingProxyType
from typing import Any, Mapping
from uuid import uuid4


class TriggerType(str, Enum):
    TIME = "time"
    MEMORY = "memory"
    RELATIONSHIP = "relationship"
    EMOTION = "emotion"


def _immutable_metadata(
    metadata: Mapping[str, Any],
) -> Mapping[str, Any]:
    if not isinstance(metadata, Mapping):
        raise TypeError("metadata must be a mapping")
    return MappingProxyType(dict(metadata))


@dataclass(frozen=True, kw_only=True, slots=True)
class TriggerSignal:
    user_id: str
    trigger_type: TriggerType
    reason: str
    signal_id: str = field(default_factory=lambda: str(uuid4()))
    reason_code: str | None = None
    context_hint: str | None = None
    subject_type: str | None = None
    subject_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.signal_id, str) or not self.signal_id.strip():
            raise ValueError("signal_id must be non-empty text")
        object.__setattr__(self, "signal_id", self.signal_id.strip())
        if self.reason_code is not None:
            if not isinstance(self.reason_code, str) or not self.reason_code.strip():
                raise ValueError("reason_code must be non-empty text when provided")
            object.__setattr__(self, "reason_code", self.reason_code.strip())
        if self.context_hint is not None:
            if not isinstance(self.context_hint, str) or not self.context_hint.strip():
                raise ValueError("context_hint must be non-empty text when provided")
            object.__setattr__(self, "context_hint", self.context_hint.strip())
        if (self.subject_type is None) != (self.subject_id is None):
            raise ValueError("subject_type and subject_id must be provided together")
        for name in ("subject_type", "subject_id"):
            value = getattr(self, name)
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{name} must be non-empty text when provided")
                object.__setattr__(self, name, value.strip())
        object.__setattr__(self, "metadata", _immutable_metadata(self.metadata))


@dataclass(frozen=True, kw_only=True, slots=True)
class ProactiveDecision:
    should_send: bool
    reason: str
    priority: float

    def __post_init__(self) -> None:
        if not isinstance(self.should_send, bool):
            raise TypeError("should_send must be a boolean")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise ValueError("reason must be non-empty text")
        if isinstance(self.priority, bool) or not isinstance(
            self.priority,
            (int, float),
        ):
            raise TypeError("priority must be a number")
        priority = float(self.priority)
        if not isfinite(priority) or not 0.0 <= priority <= 1.0:
            raise ValueError("priority must be between 0 and 1")
        object.__setattr__(self, "reason", self.reason.strip())
        object.__setattr__(self, "priority", priority)


@dataclass(frozen=True, kw_only=True, slots=True)
class ProactiveMessage:
    user_id: str
    trigger_type: TriggerType
    content: str

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, str) or not self.user_id.strip():
            raise ValueError("user_id must be non-empty text")
        if not isinstance(self.trigger_type, TriggerType):
            raise TypeError("trigger_type must be a TriggerType")
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("content must be non-empty text")
        object.__setattr__(self, "user_id", self.user_id.strip())
        object.__setattr__(self, "content", self.content.strip())
