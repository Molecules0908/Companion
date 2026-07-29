from app.core.planning.models import PlanningDecision
from app.core.planning.planner import Planner


class SimplePlanner(Planner):
    """Produce an empty plan without implying decomposition."""

    def plan(self, goal: str) -> PlanningDecision:
        return PlanningDecision(
            goal=goal,
            steps=[],
        )
