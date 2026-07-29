from dataclasses import dataclass

from app.core.events.event import Event


@dataclass(frozen=True, kw_only=True)
class ConversationTurnStarted(Event):
    """A conversation turn has started."""

    conversation_id: str
    user_id: str
    message: str


@dataclass(frozen=True, kw_only=True)
class ConversationTurnCompleted(Event):
    """A conversation turn has completed successfully."""

    conversation_id: str
    user_id: str
    message: str
    response: str


@dataclass(frozen=True, kw_only=True)
class ConversationTurnFailed(Event):
    """A conversation turn has failed."""

    conversation_id: str
    user_id: str
    message: str
    error_type: str
    error_message: str
