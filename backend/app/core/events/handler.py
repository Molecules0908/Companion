from typing import Protocol, TypeVar

from app.core.events.event import Event


EventType = TypeVar(
    "EventType",
    bound=Event,
    contravariant=True,
)


class EventHandler(Protocol[EventType]):
    """Asynchronous handler for a specific event type."""

    async def __call__(
        self,
        event: EventType,
    ) -> None:
        ...
