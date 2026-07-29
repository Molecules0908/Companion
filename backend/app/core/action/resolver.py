from abc import ABC, abstractmethod

from app.core.action.models import ActionDecision
from app.core.task.step import TaskStep


class ActionResolutionError(LookupError):
    """Raised when no explicit action rule matches a step."""


class ActionResolver(ABC):
    """Contract for resolving a task step into an action."""

    @abstractmethod
    def resolve(self, step: TaskStep) -> ActionDecision:
        """Resolve one explicit action for the supplied step."""
