from contextvars import ContextVar, Token
from dataclasses import dataclass

from app.core.companion.models import CompanionProfile


@dataclass(frozen=True, kw_only=True)
class CompanionExecutionContext:
    """Request-scoped immutable Companion profile data."""

    profile: CompanionProfile


_current_context: ContextVar[
    CompanionExecutionContext | None
] = ContextVar(
    "companion_execution_context",
    default=None,
)


def get_companion_execution_context(
) -> CompanionExecutionContext | None:
    return _current_context.get()


def bind_companion_execution_context(
    context: CompanionExecutionContext,
) -> Token[CompanionExecutionContext | None]:
    return _current_context.set(context)


def reset_companion_execution_context(
    token: Token[CompanionExecutionContext | None],
) -> None:
    _current_context.reset(token)
