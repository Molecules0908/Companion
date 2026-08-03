from contextvars import ContextVar, Token
from dataclasses import dataclass, replace
from datetime import datetime

from app.modules.emotion.state import EmotionState


@dataclass(frozen=True, kw_only=True, slots=True)
class EmotionExecutionContext:
    user_id: str
    candidate: EmotionState | None = None
    base_updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, str) or not self.user_id.strip():
            raise ValueError("user_id must be non-empty text")
        object.__setattr__(self, "user_id", self.user_id.strip())


_emotion_execution_context: ContextVar[
    EmotionExecutionContext | None
] = ContextVar("emotion_execution_context", default=None)


def bind_emotion_execution_context(
    context: EmotionExecutionContext,
) -> Token[EmotionExecutionContext | None]:
    return _emotion_execution_context.set(context)


def get_emotion_execution_context() -> EmotionExecutionContext | None:
    return _emotion_execution_context.get()


def set_candidate_emotion(
    candidate: EmotionState,
    *,
    base_updated_at: datetime | None = None,
) -> None:
    context = get_emotion_execution_context()
    if context is None:
        raise RuntimeError("EmotionExecutionContext is not bound")
    if context.candidate is not None:
        raise RuntimeError("candidate emotion is already set")
    if candidate.user_id != context.user_id:
        raise ValueError("candidate user_id does not match request user_id")
    _emotion_execution_context.set(
        replace(
            context,
            candidate=candidate,
            base_updated_at=base_updated_at,
        )
    )


def reset_emotion_execution_context(
    token: Token[EmotionExecutionContext | None],
) -> None:
    _emotion_execution_context.reset(token)
