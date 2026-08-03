from contextvars import ContextVar, Token
from dataclasses import dataclass, replace
from datetime import datetime

from app.core.avatar.models import AvatarState


@dataclass(frozen=True, kw_only=True)
class AvatarExecutionContext:
    avatar_state: AvatarState
    avatar_id: str | None = None
    baseline_updated_at: datetime | None = None
    baseline_exists: bool | None = None
    candidate_state: AvatarState | None = None

    def __post_init__(self) -> None:
        if self.avatar_id is None:
            object.__setattr__(self, "avatar_id", self.avatar_state.avatar_id)

    @property
    def effective_state(self) -> AvatarState:
        return self.candidate_state or self.avatar_state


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
    current = _avatar_execution_context.get()
    if current is None:
        return
    normalized = (
        avatar_state
        if avatar_state.avatar_id == current.avatar_id
        else replace(avatar_state, avatar_id=current.avatar_id)
    )
    _avatar_execution_context.set(
        replace(current, avatar_state=normalized)
    )


def set_avatar_candidate(
    candidate: AvatarState,
    *,
    baseline_updated_at: datetime | None,
    baseline_exists: bool | None = None,
) -> None:
    current = _avatar_execution_context.get()
    if current is None:
        raise RuntimeError("AvatarExecutionContext is not bound")
    if current.candidate_state is not None:
        raise RuntimeError("candidate AvatarState is already set")
    if candidate.avatar_id != current.avatar_id:
        raise ValueError("candidate avatar_id does not match request avatar_id")
    _avatar_execution_context.set(
        replace(
            current,
            candidate_state=candidate,
            baseline_updated_at=baseline_updated_at,
            baseline_exists=baseline_exists,
        )
    )


def reset_avatar_execution_context(
    token: Token[AvatarExecutionContext | None],
) -> None:
    _avatar_execution_context.reset(token)
