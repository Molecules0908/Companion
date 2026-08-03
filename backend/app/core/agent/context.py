from dataclasses import dataclass, field

from app.core.agent.models import ToolResult
from app.core.tools.definition import ToolDefinition
from app.core.task.models import Task
from app.core.conversation.models import ConversationMessage
from app.core.emotion import EmotionState
from app.core.knowledge import KnowledgeChunk
from app.modules.personality.context import PersonalityContext
from app.modules.relationship.context import RelationshipContext
from app.modules.emotion.context import EmotionContext
from app.core.avatar import AvatarState
from app.core.voice import VoiceContext


@dataclass(frozen=True, kw_only=True)
class AgentContext:
    """Data required to produce one agent decision."""

    user_id: str
    conversation_id: str
    message: str
    memories: list[str]
    personality: PersonalityContext | None
    emotion: EmotionContext | object | None
    tools: list[ToolDefinition]
    observations: list[ToolResult]
    tasks: list[Task] = field(default_factory=list)
    relationship: RelationshipContext | None = None
    avatar_state: AvatarState | None = None
    voice_context: VoiceContext | None = None
    conversation_history: list[ConversationMessage] = field(
        default_factory=list
    )
    emotion_state: EmotionState | None = None
    knowledge_context: list[KnowledgeChunk] = field(
        default_factory=list
    )

    def __post_init__(self) -> None:
        if not all(
            isinstance(tool, ToolDefinition)
            for tool in self.tools
        ):
            raise TypeError(
                "AgentContext tools must contain "
                "ToolDefinition values"
            )
