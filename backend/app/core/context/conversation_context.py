from dataclasses import dataclass, field

from app.modules.personality.context import PersonalityContext
from app.modules.relationship.context import RelationshipContext
from app.modules.emotion.context import EmotionContext
from app.core.avatar import AvatarState
from app.core.voice import VoiceContext


@dataclass
class ConversationContext:
    """
    Runtime context for a single conversation turn.

    This object only stores temporary state.
    It does not persist data.
    """

    user_id: str

    message: str

    memories: list[str] = field(
        default_factory=list
    )

    personality: PersonalityContext | None = None

    relationship: RelationshipContext | None = None

    emotion: EmotionContext | None = None

    avatar_state: AvatarState | None = None

    voice_context: VoiceContext | None = None

    metadata: dict[str, str] = field(
        default_factory=dict
    )
