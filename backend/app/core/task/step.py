from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.task.step_state import TaskStepStatus


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class TaskStep:
    """An immutable snapshot of one tracked task step."""

    task_id: str
    title: str
    status: TaskStepStatus
    order: int
    step_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)
