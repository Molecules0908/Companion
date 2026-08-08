from app.modules.emotion.state import EmotionState
from app.modules.proactive.models import TriggerSignal, TriggerType


class EmotionTriggerSource:
    """Convert a high-intensity negative Companion emotion into a trigger."""

    def create(self, state: EmotionState) -> TriggerSignal | None:
        if state.valence > -0.5 or state.intensity < 0.7:
            return None
        return TriggerSignal(
            user_id=state.user_id,
            trigger_type=TriggerType.EMOTION,
            reason="I wanted to check in with you.",
            reason_code="emotion.check_in_candidate",
            metadata={"priority": state.intensity},
        )
