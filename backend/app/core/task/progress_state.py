from enum import Enum


class TaskProgressStatus(str, Enum):
    """Derived execution progress state for a Task."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
