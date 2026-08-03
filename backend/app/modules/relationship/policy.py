from dataclasses import replace
from datetime import datetime
from typing import Protocol

from app.modules.relationship.models import RelationshipState


class RelationshipUpdatePolicy(Protocol):
    def apply(
        self,
        state: RelationshipState,
        occurred_at: datetime,
    ) -> RelationshipState: ...


class DefaultRelationshipUpdatePolicy:
    """Deterministic v0.80 policy for a completed interaction."""

    def apply(
        self,
        state: RelationshipState,
        occurred_at: datetime,
    ) -> RelationshipState:
        return replace(
            state,
            familiarity=min(1.0, state.familiarity + 0.01),
            interaction_count=state.interaction_count + 1,
            last_interaction_time=occurred_at,
            updated_at=occurred_at,
        )
