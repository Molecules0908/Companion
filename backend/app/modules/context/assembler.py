from collections.abc import Callable
from datetime import datetime, timezone
import logging

from app.core.agent.context import AgentContext
from app.core.agent.state import AgentState
from app.core.avatar import AvatarState
from app.core.companion import CompanionProfile
from app.core.contracts.conversation import ConversationProvider
from app.core.contracts.memory import MemoryProvider
from app.core.knowledge import KnowledgeChunk
from app.core.task.models import Task
from app.core.tools.definition import ToolDefinition
from app.core.voice import VoiceContext
from app.modules.emotion.context import EmotionContext, EmotionContextBuilder
from app.modules.emotion.execution_context import (
    get_emotion_execution_context,
    set_candidate_emotion,
)
from app.modules.emotion.policy import EmotionPolicy
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.state import EmotionState
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.context import (
    PersonalityContext,
    PersonalityContextBuilder,
)
from app.modules.personality.provider import PersonalityProvider
from app.modules.relationship.context import (
    RelationshipContext,
    RelationshipContextBuilder,
)
from app.modules.relationship.provider import RelationshipProvider


logger = logging.getLogger(__name__)


class ContextAssembler:
    """Build one AgentContext from existing runtime providers."""

    def __init__(
        self,
        *,
        memory: MemoryProvider,
        personality: PersonalityProvider | None = None,
        relationship: RelationshipProvider | None = None,
        emotion: EmotionProvider | None = None,
        conversation: ConversationProvider | None = None,
        personality_context_builder: PersonalityContextBuilder | None = None,
        relationship_context_builder: RelationshipContextBuilder | None = None,
        emotion_policy: EmotionPolicy | None = None,
        emotion_context_builder: EmotionContextBuilder | None = None,
        emotion_clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.memory = memory
        self.personality = personality
        self.relationship = relationship
        self.emotion = emotion
        self.conversation = conversation
        self.personality_context_builder = (
            personality_context_builder or PersonalityContextBuilder()
        )
        self.relationship_context_builder = (
            relationship_context_builder or RelationshipContextBuilder()
        )
        self.emotion_policy = emotion_policy
        self.emotion_context_builder = (
            emotion_context_builder or EmotionContextBuilder()
        )
        self.emotion_clock = emotion_clock or (
            lambda: datetime.now(timezone.utc)
        )

    async def assemble(
        self,
        state: AgentState,
        *,
        profile: CompanionProfile | None = None,
        tools: list[ToolDefinition] | None = None,
        tasks: list[Task] | None = None,
        avatar_state: AvatarState | None = None,
        voice_context: VoiceContext | None = None,
        avatar_state_factory: Callable[[], AvatarState | None] | None = None,
        voice_context_factory: Callable[[], VoiceContext | None] | None = None,
        knowledge_context: list[KnowledgeChunk] | None = None,
    ) -> AgentContext:
        memories = await self.memory.retrieve(
            user_id=state.user_id,
            query=state.user_message,
        )
        personality = self._get_personality_context(
            state.user_id,
            profile=profile,
        )
        relationship = self._get_relationship_context(state.user_id)
        emotion = self._get_emotion_context(
            state.user_id,
            state.user_message,
        )
        if avatar_state_factory is not None:
            avatar_state = avatar_state_factory()
        if voice_context_factory is not None:
            voice_context = voice_context_factory()
        conversation_history = (
            self.conversation.get_recent_messages(
                state.conversation_id,
                state.user_id,
                limit=10,
                exclude_message_id=state.current_message_id,
            )
            if self.conversation is not None
            else []
        )
        return AgentContext(
            user_id=state.user_id,
            conversation_id=state.conversation_id,
            message=state.user_message,
            memories=memories,
            personality=personality,
            relationship=relationship,
            emotion=emotion,
            avatar_state=avatar_state,
            voice_context=voice_context,
            tools=list(tools or []),
            observations=list(state.tool_results),
            tasks=list(tasks or []),
            conversation_history=conversation_history,
            emotion_state=state.emotion_state,
            knowledge_context=list(knowledge_context or []),
        )

    def _get_personality_context(
        self,
        user_id: str,
        *,
        profile: CompanionProfile | None,
    ) -> PersonalityContext | None:
        try:
            resolved = profile
            if resolved is None and self.personality is not None:
                if hasattr(self.personality, "get_personality"):
                    resolved = self.personality.get_personality(user_id)
                else:
                    legacy = self.personality.get_profile()
                    resolved = LegacyPersonalityAdapter().to_companion_profile(
                        legacy
                    )
            if resolved is None:
                return None
            return self.personality_context_builder.build(resolved)
        except Exception:
            logger.exception(
                "Personality retrieval failed for user %s",
                user_id,
            )
            return None

    def _get_relationship_context(
        self,
        user_id: str,
    ) -> RelationshipContext | None:
        if self.relationship is None:
            return None
        try:
            state = self.relationship.get_relationship(user_id)
            if state is None:
                return None
            return self.relationship_context_builder.build(state)
        except Exception:
            logger.exception(
                "Relationship retrieval failed for user %s",
                user_id,
            )
            return None

    def _get_emotion_context(
        self,
        user_id: str,
        message: str,
    ) -> EmotionContext | None:
        if self.emotion is None or self.emotion_policy is None:
            return None
        try:
            execution_context = get_emotion_execution_context()
            if execution_context is not None:
                if execution_context.user_id != user_id:
                    raise ValueError("Emotion execution context user mismatch")
                if execution_context.candidate is not None:
                    return self.emotion_context_builder.build(
                        execution_context.candidate
                    )

            state = self.emotion.get_emotion(user_id)
            if state is None:
                now = self.emotion_clock()
                state = EmotionState(
                    user_id=user_id,
                    created_at=now,
                    updated_at=now,
                )
            candidate = self.emotion_policy.evaluate(
                state,
                message,
                self.emotion_clock(),
            )
            context = self.emotion_context_builder.build(candidate)
            if execution_context is not None:
                set_candidate_emotion(
                    candidate,
                    base_updated_at=state.updated_at,
                )
            return context
        except Exception:
            logger.exception(
                "Companion emotion evaluation failed for user %s",
                user_id,
            )
            return None
