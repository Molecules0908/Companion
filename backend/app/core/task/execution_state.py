from enum import Enum


class TaskExecutionStatus(str, Enum):
    """Lifecycle state of one task execution record."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
