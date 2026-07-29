from abc import ABC, abstractmethod

from app.core.planning.models import PlanningDecision


class Planner(ABC):
    """Contract for producing an explicit planning decision."""

    @abstractmethod
    def plan(self, goal: str) -> PlanningDecision:
        """Produce a plan for the supplied goal."""
