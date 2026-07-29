from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.core.task.progress_state import (
    TaskProgressStatus,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class TaskProgress:
    """A derived observation snapshot of Task execution progress."""

    task_id: str
    total_steps: int
    completed_steps: int
    failed_steps: int
    current_step_id: str | None
    status: TaskProgressStatus
    created_at: datetime = field(default_factory=_utc_now)
