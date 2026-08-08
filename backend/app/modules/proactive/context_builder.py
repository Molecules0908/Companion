from app.core.contracts.memory import MemoryProvider
from app.modules.companion.identity import IdentityResolver
from app.modules.emotion.provider import EmotionProvider
from app.modules.proactive.context import ProactiveContext
from app.modules.proactive.models import TriggerSignal
from app.modules.relationship.provider import RelationshipProvider


class ProactiveContextBuilder:
    """Aggregate existing runtime providers into a proactive snapshot."""

    def __init__(
        self,
        *,
        companion_id: str,
        identity_resolver: IdentityResolver,
        memory: MemoryProvider,
        relationship: RelationshipProvider,
        emotion: EmotionProvider,
    ) -> None:
        if not isinstance(companion_id, str) or not companion_id.strip():
            raise ValueError("companion_id must be non-empty text")
        self.companion_id = companion_id.strip()
        self.identity_resolver = identity_resolver
        self.memory = memory
        self.relationship = relationship
        self.emotion = emotion

    async def build(self, trigger: TriggerSignal) -> ProactiveContext:
        identity = self.identity_resolver.resolve(self.companion_id)
        memories = await self.memory.retrieve(
            trigger.user_id,
            trigger.context_hint or trigger.reason_code or trigger.reason,
        )
        relationship = self.relationship.get_relationship(trigger.user_id)
        emotion = self.emotion.get_emotion(trigger.user_id)
        return ProactiveContext(
            identity=identity,
            personality=identity.personality,
            relevant_memories=tuple(memories),
            relationship=relationship,
            emotion=emotion,
            trigger=trigger,
        )
