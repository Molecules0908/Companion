from typing import Protocol, runtime_checkable

from app.modules.proactive.context import ProactiveContext


class ProactiveMessageGenerator(Protocol):
    def generate(self, context: ProactiveContext) -> str: ...


@runtime_checkable
class AsyncProactiveMessageGenerator(Protocol):
    async def generate(self, context: ProactiveContext) -> str: ...


class FakeProactiveGenerator:
    """Deterministic generator for tests without an LLM dependency."""

    def generate(self, context: ProactiveContext) -> str:
        return (
            f"{context.identity.profile.name}: "
            f"{context.trigger.reason_code or context.trigger.reason}"
        )
