from app.memory.models import Memory
from app.memory.types import MemoryType
from app.modules.proactive.models import TriggerSignal, TriggerType


class MemoryTriggerSource:
    """Convert an important experience Memory into a trigger."""

    def create(
        self,
        user_id: str,
        memory: Memory,
    ) -> TriggerSignal | None:
        if (
            memory.type is not MemoryType.EXPERIENCE
            or memory.importance < 0.7
        ):
            return None
        return TriggerSignal(
            user_id=user_id,
            trigger_type=TriggerType.MEMORY,
            reason=f"Follow up on: {memory.content}",
            reason_code="memory.follow_up_due",
            context_hint=memory.content,
            metadata={"priority": memory.importance},
        )
