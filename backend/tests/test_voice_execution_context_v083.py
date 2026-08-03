from app.core.voice import VoiceContext, VoiceExecutionContext, VoiceProfile, VoiceStyle
from app.core.voice.execution_context import (
    bind_voice_execution_context,
    get_voice_execution_context,
    reset_voice_execution_context,
    set_voice_context,
)


def test_request_voice_context_can_be_set_and_reset():
    token = bind_voice_execution_context(VoiceExecutionContext(user_id="u"))
    context = VoiceContext(profile=VoiceProfile.default(), style=VoiceStyle())
    try:
        set_voice_context(context)
        assert get_voice_execution_context().voice_context == context
    finally:
        reset_voice_execution_context(token)
    assert get_voice_execution_context() is None

