from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.task.state import TaskStatus


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class Task:
    """An immutable snapshot of a tracked user task."""

    user_id: str
    title: str
    description: str
    status: TaskStatus
    task_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

