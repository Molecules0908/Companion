from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class VoiceExecutionContext:
    input_id: str | None = None
    output_id: str | None = None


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


def reset_voice_execution_context(
    token: Token[VoiceExecutionContext | None],
) -> None:
    _voice_execution_context.reset(token)
