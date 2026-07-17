from app.plugins.llm.base import LLMPlugin


class MockLLM(LLMPlugin):
    """
    Simple fake LLM implementation.
    Used for development and testing.
    """

    async def generate(
        self,
        prompt: str,
    ) -> str:

        return "mock response"