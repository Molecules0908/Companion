from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.avatar import AvatarLifecycleEvent, AvatarState
from app.core.voice import VoiceContext


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class ConversationMessage:
    """An immutable snapshot of one user conversation message."""

    user_id: str
    role: str
    content: str
    conversation_id: str = field(default_factory=_new_id)
    message_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if self.role not in {"user", "assistant"}:
            raise ValueError(
                f"Unsupported conversation role: {self.role}"
            )


@dataclass(frozen=True, kw_only=True)
class ChatResult:
    """The reply and effective persistent conversation ID."""

    reply: str
    conversation_id: str
    avatar_state: AvatarState = field(
        default_factory=AvatarState.default
    )
    lifecycle_events: tuple[AvatarLifecycleEvent, ...] = ()
    voice_context: VoiceContext | None = None
