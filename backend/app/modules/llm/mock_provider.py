from app.core.llm.models import LLMResponse


class MockLLMProvider:
    def __init__(
        self,
        content: str = "mock response",
        provider: str = "mock",
        model: str | None = None,
    ):
        self.content = content
        self.provider = provider
        self.model = model
        self.last_prompt: str | None = None

    async def generate(
        self,
        prompt: str,
    ) -> LLMResponse:
        self.last_prompt = prompt
        return LLMResponse(
            content=self.content,
            provider=self.provider,
            model=self.model,
        )
