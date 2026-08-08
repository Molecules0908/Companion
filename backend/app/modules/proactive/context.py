from dataclasses import dataclass

from app.modules.companion.identity import ResolvedIdentity
from app.modules.emotion.state import EmotionState
from app.modules.personality.context import PersonalityContext
from app.modules.proactive.models import TriggerSignal
from app.modules.relationship.models import RelationshipState


@dataclass(frozen=True, kw_only=True, slots=True)
class ProactiveContext:
    """Read-only runtime snapshot for one proactive generation request."""

    identity: ResolvedIdentity
    personality: PersonalityContext
    relevant_memories: tuple[str, ...]
    relationship: RelationshipState | None
    emotion: EmotionState | None
    trigger: TriggerSignal

    def __post_init__(self) -> None:
        if self.personality is not self.identity.personality:
            raise ValueError(
                "personality must reference identity.personality"
            )
        if not isinstance(self.relevant_memories, tuple):
            raise TypeError("relevant_memories must be a tuple")
