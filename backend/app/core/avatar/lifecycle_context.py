from contextvars import ContextVar, Token
from dataclasses import dataclass

from app.core.avatar.lifecycle import (
    AvatarLifecycleEvent,
    AvatarLifecycleState,
)


@dataclass(frozen=True, kw_only=True)
class AvatarLifecycleContext:
    current_state: AvatarLifecycleState
    events: tuple[AvatarLifecycleEvent, ...] = ()


_avatar_lifecycle_context: ContextVar[
    AvatarLifecycleContext | None
] = ContextVar(
    "avatar_lifecycle_context",
    default=None,
)


def bind_avatar_lifecycle_context(
    context: AvatarLifecycleContext,
) -> Token[AvatarLifecycleContext | None]:
    return _avatar_lifecycle_context.set(context)


def get_avatar_lifecycle_context(
) -> AvatarLifecycleContext | None:
    return _avatar_lifecycle_context.get()


def transition_avatar_lifecycle(
    state: AvatarLifecycleState,
) -> None:
    current = _avatar_lifecycle_context.get()
    if current is None:
        return
    event = AvatarLifecycleEvent(state=state)
    _avatar_lifecycle_context.set(
        AvatarLifecycleContext(
            current_state=state,
            events=(*current.events, event),
        )
    )


def reset_avatar_lifecycle_context(
    token: Token[AvatarLifecycleContext | None],
) -> None:
    _avatar_lifecycle_context.reset(token)
