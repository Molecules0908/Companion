from contextvars import ContextVar, Token
from dataclasses import dataclass

from app.core.avatar.models import AvatarState


@dataclass(frozen=True, kw_only=True)
class AvatarExecutionContext:
    avatar_state: AvatarState


_avatar_execution_context: ContextVar[
    AvatarExecutionContext | None
] = ContextVar(
    "avatar_execution_context",
    default=None,
)


def bind_avatar_execution_context(
    context: AvatarExecutionContext,
) -> Token[AvatarExecutionContext | None]:
    return _avatar_execution_context.set(context)


def get_avatar_execution_context(
) -> AvatarExecutionContext | None:
    return _avatar_execution_context.get()


def update_avatar_execution_state(
    avatar_state: AvatarState,
) -> None:
    if _avatar_execution_context.get() is None:
        return
    _avatar_execution_context.set(
        AvatarExecutionContext(
            avatar_state=avatar_state,
        )
    )


def reset_avatar_execution_context(
    token: Token[AvatarExecutionContext | None],
) -> None:
    _avatar_execution_context.reset(token)
