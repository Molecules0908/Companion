from contextvars import ContextVar, Token
from dataclasses import dataclass

from app.core.vision.models import validate_confidence


@dataclass(frozen=True, kw_only=True)
class VisionExecutionContext:
    """Request-scoped data from a successful identity match."""

    user_id: str
    confidence: float

    def __post_init__(self) -> None:
        validate_confidence(self.confidence)


_current_context: ContextVar[
    VisionExecutionContext | None
] = ContextVar(
    "vision_execution_context",
    default=None,
)


def bind_vision_execution_context(
    context: VisionExecutionContext,
) -> Token[VisionExecutionContext | None]:
    return _current_context.set(context)


def get_vision_execution_context(
) -> VisionExecutionContext | None:
    return _current_context.get()


def reset_vision_execution_context(
    token: Token[VisionExecutionContext | None],
) -> None:
    _current_context.reset(token)
