from app.core.companion import CompanionProfile
from app.core.voice import (
    VoiceExecutionContext,
    bind_voice_execution_context,
    get_voice_execution_context,
    reset_voice_execution_context,
)
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)
from app.modules.emotion.execution_context import (
    EmotionExecutionContext,
    bind_emotion_execution_context,
    set_candidate_emotion,
    reset_emotion_execution_context,
)
from app.modules.emotion.state import EmotionState
from app.modules.voice.profile_provider import VoiceProfileProvider
from app.modules.voice.style_policy import VoiceStylePolicy
from app.core.voice import VoiceProfile
from app.core.orchestrator.orchestrator import ConversationOrchestrator


class Repository:
    def get_profile(self, voice_id):
        return VoiceProfile.default()


def test_orchestrator_builds_request_voice_context_from_cognitive_snapshots():
    orchestrator = ConversationOrchestrator(
        memory=object(), llm=object(), output=object(),
        voice=VoiceProfileProvider(Repository()),
        voice_style_policy=VoiceStylePolicy(),
    )
    profile = CompanionProfile(
        name="Companion", personality="warm", speaking_style="friendly"
    )
    companion_token = bind_companion_execution_context(
        CompanionExecutionContext(profile=profile)
    )
    emotion_token = bind_emotion_execution_context(EmotionExecutionContext(user_id="u"))
    voice_token = bind_voice_execution_context(VoiceExecutionContext(user_id="u"))
    try:
        set_candidate_emotion(
            EmotionState(user_id="u", dominant_emotion="excited", intensity=0.8)
        )
        context = orchestrator._get_voice_context("u")
        assert context.style.tone == "bright"
        assert get_voice_execution_context().voice_context == context
    finally:
        reset_voice_execution_context(voice_token)
        reset_emotion_execution_context(emotion_token)
        reset_companion_execution_context(companion_token)


def test_orchestrator_voice_context_fails_open():
    class BrokenProvider:
        def get_profile(self, voice_id):
            raise RuntimeError("offline")

    orchestrator = ConversationOrchestrator(
        memory=object(), llm=object(), output=object(),
        voice=BrokenProvider(), voice_style_policy=VoiceStylePolicy(),
    )
    assert orchestrator._get_voice_context("u") is None
