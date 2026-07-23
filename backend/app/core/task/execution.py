from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.task.execution_state import (
    TaskExecutionStatus,
)


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class TaskExecution:
    """An immutable snapshot of one task step execution."""

    step_id: str
    status: TaskExecutionStatus
    result: str | None = None
    error: str | None = None
    execution_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    finished_at: datetime | None = None
