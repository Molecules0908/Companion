from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class ExecutionRequest:
    """An immutable request to execute one tool for a task step."""

    step_id: str
    tool_name: str
    arguments: dict[str, object]
    request_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "arguments",
            dict(self.arguments),
        )
