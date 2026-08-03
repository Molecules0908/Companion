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
from app.modules.relationship.service import RelationshipService
from app.modules.emotion.execution_context import (
    EmotionExecutionContext,
    bind_emotion_execution_context,
    get_emotion_execution_context,
    reset_emotion_execution_context,
)
from app.modules.emotion.service import EmotionService as CompanionEmotionService
from app.modules.avatar.service import AvatarService
from app.core.voice import VoiceExecutionContext
from app.core.voice.execution_context import (
    bind_voice_execution_context,
    get_voice_execution_context,
    reset_voice_execution_context,
)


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
        relationship_service: RelationshipService | None = None,
        companion_emotion_service: CompanionEmotionService | None = None,
        avatar_id: str = "default",
        avatar_service: AvatarService | None = None,
    ) -> None:
        self.conversation_service = conversation_service
        self.agent_controller = agent_controller
        self.companion_service = companion_service
        self.companion_id = companion_id
        self.memory_extractor = memory_extractor
        self.memory_service = memory_service
        self.emotion_detector = emotion_detector
        self.relationship_service = relationship_service
        self.companion_emotion_service = companion_emotion_service
        self.avatar_id = avatar_id
        self.avatar_service = avatar_service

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
        emotion_token = bind_emotion_execution_context(
            EmotionExecutionContext(user_id=user_id)
        )
        voice_token = bind_voice_execution_context(
            VoiceExecutionContext(user_id=user_id)
        )
        voice_context = None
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
            profile = self.companion_service.get_companion(
                self.companion_id
            )
            companion_token = bind_companion_execution_context(
                CompanionExecutionContext(profile=profile)
            )
            avatar_token = self._bind_avatar_context()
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
                avatar_context.effective_state
                if avatar_context is not None
                else AvatarState.default()
            )
            self.conversation_service.create_message(
                user_id,
                "assistant",
                reply,
                conversation_id=active_conversation_id,
            )
            self._record_relationship_interaction(user_id)
            self._commit_candidate_emotion(user_id)
            self._commit_candidate_avatar()
            request_voice = get_voice_execution_context()
            voice_context = (
                request_voice.voice_context if request_voice is not None else None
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
            reset_emotion_execution_context(emotion_token)
            reset_voice_execution_context(voice_token)
            reset_avatar_lifecycle_context(lifecycle_token)
        return ChatResult(
            reply=reply,
            conversation_id=active_conversation_id,
            avatar_state=avatar_state,
            lifecycle_events=lifecycle_events,
            voice_context=voice_context,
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

    def _record_relationship_interaction(self, user_id: str) -> None:
        if self.relationship_service is None:
            return
        try:
            self.relationship_service.record_interaction(user_id)
        except Exception:
            logger.exception(
                "Relationship update failed for user %s",
                user_id,
            )

    def _commit_candidate_emotion(self, user_id: str) -> None:
        if self.companion_emotion_service is None:
            return
        execution_context = get_emotion_execution_context()
        candidate = (
            execution_context.candidate
            if execution_context is not None
            else None
        )
        if candidate is None:
            return
        try:
            self.companion_emotion_service.commit_candidate(
                candidate,
                expected_user_id=user_id,
                expected_updated_at=execution_context.base_updated_at,
            )
        except Exception:
            logger.exception(
                "Companion emotion update failed for user %s",
                user_id,
            )

    def _commit_candidate_avatar(self) -> None:
        if self.avatar_service is None:
            return
        context = get_avatar_execution_context()
        if context is None or context.candidate_state is None:
            return
        try:
            self.avatar_service.commit_candidate(
                context.candidate_state,
                expected_avatar_id=self.avatar_id,
                expected_updated_at=context.baseline_updated_at,
                expected_exists=context.baseline_exists,
            )
        except Exception:
            logger.exception("Avatar update failed for avatar %s", self.avatar_id)

    def _bind_avatar_context(self):
        try:
            return bind_avatar_execution_context(
                AvatarExecutionContext(
                    avatar_state=AvatarState.default(
                        avatar_id=self.avatar_id
                    ),
                    avatar_id=self.avatar_id,
                )
            )
        except Exception:
            logger.exception("Avatar request context is unavailable")
            return None
