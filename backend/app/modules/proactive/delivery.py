from typing import Protocol

from app.modules.proactive.models import ProactiveMessage


class ProactiveMessageDeliveryPort(Protocol):
    def deliver(self, message: ProactiveMessage) -> None: ...


class FakeDelivery:
    """In-memory delivery adapter for tests and local composition."""

    def __init__(self) -> None:
        self._messages: list[ProactiveMessage] = []

    @property
    def messages(self) -> tuple[ProactiveMessage, ...]:
        return tuple(self._messages)

    def deliver(self, message: ProactiveMessage) -> None:
        self._messages.append(message)
