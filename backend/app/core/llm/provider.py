from typing import Protocol, runtime_checkable

from app.core.llm.models import LLMResponse


@runtime_checkable
class LLMProvider(Protocol):
    async def generate(
        self,
        prompt: str,
    ) -> LLMResponse: ...
