from enum import Enum


class TaskStatus(str, Enum):
    """Lifecycle state of a tracked task."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

