import asyncio
from abc import ABC, abstractmethod
from typing import TypeVar, cast

from app.core.events.event import Event
from app.core.events.handler import EventHandler


EventType = TypeVar(
    "EventType",
    bound=Event,
)


class EventBus(ABC):
    """Contract for publishing and subscribing to events."""

    @abstractmethod
    def subscribe(
        self,
        event_type: type[EventType],
        handler: EventHandler[EventType],
    ) -> None:
        """Subscribe a handler to one concrete event type."""

    @abstractmethod
    def unsubscribe(
        self,
        event_type: type[EventType],
        handler: EventHandler[EventType],
    ) -> None:
        """Unsubscribe a handler from one concrete event type."""

    @abstractmethod
    async def publish(
        self,
        event: EventType,
    ) -> None:
        """Publish an event to its subscribed handlers."""


class InMemoryEventBus(EventBus):
    """Process-local, non-persistent asynchronous event bus."""

    def __init__(
        self,
    ):
        self._handlers: dict[
            type[Event],
            list[EventHandler[Event]],
        ] = {}

    def subscribe(
        self,
        event_type: type[EventType],
        handler: EventHandler[EventType],
    ) -> None:
        handlers = self._handlers.setdefault(
            event_type,
            [],
        )
        stored_handler = cast(
            EventHandler[Event],
            handler,
        )

        if not any(
            registered == stored_handler
            for registered in handlers
        ):
            handlers.append(stored_handler)

    def unsubscribe(
        self,
        event_type: type[EventType],
        handler: EventHandler[EventType],
    ) -> None:
        handlers = self._handlers.get(
            event_type,
        )

        if handlers is None:
            return

        self._handlers[event_type] = [
            registered
            for registered in handlers
            if registered != handler
        ]

        if not self._handlers[event_type]:
            del self._handlers[event_type]

    async def publish(
        self,
        event: EventType,
    ) -> None:
        handlers = list(
            self._handlers.get(
                type(event),
                [],
            )
        )

        await asyncio.gather(
            *(handler(event) for handler in handlers)
        )
