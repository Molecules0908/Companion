import logging
from uuid import uuid4

from app.core.agent.controller import AgentController
from app.core.avatar import AvatarState
from app.core.avatar.execution_context import (
    AvatarExecutionContext,
    bind_avatar_execution_context,
    get_avatar_execution_context,
    reset_avatar_execution_context,
)
from app.core.avatar.lifecycle import AvatarLifecycleState
from app.core.avatar.lifecycle_context import (
    AvatarLifecycleContext,
    bind_avatar_lifecycle_context,
    get_avatar_lifecycle_context,
    reset_avatar_lifecycle_context,
    transition_avatar_lifecycle,
)
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)
from app.core.memory import MemoryExtractor
from app.core.conversation import ChatResult
from app.core.emotion import EmotionDetector, EmotionState
from app.modules.companion.service import CompanionService
from app.modules.conversation.service import ConversationService
from app.modules.memory.service import MemoryService
from app.modules.personality.service import PersonalityService


logger = logging.getLogger(__name__)


class ChatService:
    """Coordinate persisted user input with one Agent run."""

    def __init__(
        self,
        conversation_service: ConversationService,
        agent_controller: AgentController,
        companion_service: CompanionService,
        companion_id: str,
        *,
        memory_extractor: MemoryExtractor | None = None,
        memory_service: MemoryService | None = None,
        emotion_detector: EmotionDetector | None = None,
        personality_service: PersonalityService | None = None,
    ) -> None:
        self.conversation_service = conversation_service
        self.agent_controller = agent_controller
        self.companion_service = companion_service
        self.companion_id = companion_id
        self.memory_extractor = memory_extractor
        self.memory_service = memory_service
        self.emotion_detector = emotion_detector
        self.personality_service = personality_service

    async def chat(
        self,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
    ) -> ChatResult:
        active_conversation_id = (
            conversation_id or str(uuid4())
        )
        user_message = self.conversation_service.create_message(
            user_id,
            "user",
            message,
            conversation_id=active_conversation_id,
        )
        lifecycle_token = bind_avatar_lifecycle_context(
            AvatarLifecycleContext(
                current_state=AvatarLifecycleState.IDLE,
            )
        )
        companion_token = None
        avatar_token = None
        lifecycle_events = ()
        transition_avatar_lifecycle(
            AvatarLifecycleState.LISTENING
        )
        try:
            emotion_state = self._detect_emotion(
                user_id,
                message,
            )
            self._extract_and_persist_memories(
                user_id,
                message,
            )
            profile = (
                self.personality_service.get_personality()
                if self.personality_service is not None
                else self.companion_service.get_companion(
                    self.companion_id
                )
            )
            companion_token = bind_companion_execution_context(
                CompanionExecutionContext(profile=profile)
            )
            avatar_token = bind_avatar_execution_context(
                AvatarExecutionContext(
                    avatar_state=AvatarState.default(),
                )
            )
            transition_avatar_lifecycle(
                AvatarLifecycleState.THINKING
            )
            reply = await self.agent_controller.run(
                user_id=user_id,
                conversation_id=active_conversation_id,
                message=message,
                current_message_id=user_message.message_id,
                emotion_state=emotion_state,
            )
            transition_avatar_lifecycle(
                AvatarLifecycleState.SPEAKING
            )
            avatar_context = get_avatar_execution_context()
            avatar_state = (
                avatar_context.avatar_state
                if avatar_context is not None
                else AvatarState.default()
            )
            self.conversation_service.create_message(
                user_id,
                "assistant",
                reply,
                conversation_id=active_conversation_id,
            )
        finally:
            lifecycle_context = get_avatar_lifecycle_context()
            if (
                lifecycle_context is not None
                and lifecycle_context.current_state
                is not AvatarLifecycleState.IDLE
            ):
                transition_avatar_lifecycle(
                    AvatarLifecycleState.IDLE
                )
            lifecycle_context = get_avatar_lifecycle_context()
            if lifecycle_context is not None:
                lifecycle_events = lifecycle_context.events
            if avatar_token is not None:
                reset_avatar_execution_context(avatar_token)
            if companion_token is not None:
                reset_companion_execution_context(
                    companion_token
                )
            reset_avatar_lifecycle_context(lifecycle_token)
        return ChatResult(
            reply=reply,
            conversation_id=active_conversation_id,
            avatar_state=avatar_state,
            lifecycle_events=lifecycle_events,
        )

    def _detect_emotion(
        self,
        user_id: str,
        message: str,
    ) -> EmotionState | None:
        if self.emotion_detector is None:
            return None

        try:
            return self.emotion_detector.detect(message)
        except Exception:
            logger.exception(
                "Emotion detection failed for user %s",
                user_id,
            )
            return None

    def _extract_and_persist_memories(
        self,
        user_id: str,
        message: str,
    ) -> None:
        if (
            self.memory_extractor is None
            or self.memory_service is None
        ):
            return

        try:
            candidates = self.memory_extractor.extract(
                message,
                user_id,
            )
        except Exception:
            logger.exception(
                "Memory extraction failed for user %s",
                user_id,
            )
            return

        for candidate in candidates:
            self.memory_service.create_memory(
                user_id=user_id,
                key=candidate.key,
                value=candidate.value,
                category=candidate.category,
            )
