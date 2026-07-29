from app.core.llm.models import LLMResponse
from app.core.llm.provider import LLMProvider


class LLMService:
    def __init__(
        self,
        provider: LLMProvider,
    ):
        self.provider = provider

    async def generate(
        self,
        prompt: str,
    ) -> LLMResponse:
        return await self.provider.generate(prompt)
