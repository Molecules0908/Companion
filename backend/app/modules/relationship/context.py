from dataclasses import dataclass
from datetime import datetime

from app.modules.relationship.models import RelationshipState


@dataclass(frozen=True, kw_only=True, slots=True)
class RelationshipContext:
    familiarity: float
    trust: float
    affection: float
    interaction_count: int
    last_interaction_time: datetime | None


class RelationshipContextBuilder:
    """Build an immutable Agent context from one state snapshot."""

    def build(self, state: RelationshipState) -> RelationshipContext:
        return RelationshipContext(
            familiarity=state.familiarity,
            trust=state.trust,
            affection=state.affection,
            interaction_count=state.interaction_count,
            last_interaction_time=state.last_interaction_time,
        )
