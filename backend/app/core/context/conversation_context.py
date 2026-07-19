from dataclasses import dataclass, field

from app.modules.personality.profile import PersonalityProfile
from app.modules.emotion.state import EmotionState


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

    personality: PersonalityProfile | None = None

    emotion: EmotionState | None = None

    metadata: dict[str, str] = field(
        default_factory=dict
    )