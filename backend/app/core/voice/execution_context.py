from contextvars import ContextVar, Token
from dataclasses import dataclass, replace

from app.core.voice.models import VoiceContext


@dataclass(frozen=True, kw_only=True)
class VoiceExecutionContext:
    user_id: str = "default"
    input_id: str | None = None
    output_id: str | None = None
    voice_context: VoiceContext | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, str) or not self.user_id.strip():
            raise ValueError("user_id must be non-empty text")
        object.__setattr__(self, "user_id", self.user_id.strip())


_voice_execution_context: ContextVar[VoiceExecutionContext | None] = ContextVar(
    "voice_execution_context",
    default=None,
)


def bind_voice_execution_context(
    context: VoiceExecutionContext,
) -> Token[VoiceExecutionContext | None]:
    return _voice_execution_context.set(context)


def get_voice_execution_context() -> VoiceExecutionContext | None:
    return _voice_execution_context.get()


def set_voice_context(voice_context: VoiceContext) -> None:
    context = get_voice_execution_context()
    if context is None:
        raise RuntimeError("VoiceExecutionContext is not bound")
    _voice_execution_context.set(replace(context, voice_context=voice_context))


def reset_voice_execution_context(
    token: Token[VoiceExecutionContext | None],
) -> None:
    _voice_execution_context.reset(token)
