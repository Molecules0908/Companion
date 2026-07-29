from enum import Enum


class TaskStepStatus(str, Enum):
    """Lifecycle state of a tracked task step."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
