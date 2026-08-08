from datetime import datetime, timedelta

from app.modules.proactive.models import TriggerSignal, TriggerType
from app.modules.relationship.models import RelationshipState


class RelationshipTriggerSource:
    """Convert a sufficiently long interaction gap into a trigger."""

    INACTIVITY_THRESHOLD = timedelta(days=30)

    def create(
        self,
        state: RelationshipState,
        now: datetime,
    ) -> TriggerSignal | None:
        if state.last_interaction_time is None:
            return None
        if now - state.last_interaction_time < self.INACTIVITY_THRESHOLD:
            return None
        return TriggerSignal(
            user_id=state.user_id,
            trigger_type=TriggerType.RELATIONSHIP,
            reason="It has been a while. How have you been?",
            reason_code="relationship.inactivity_threshold",
            metadata={"priority": 0.7},
        )
