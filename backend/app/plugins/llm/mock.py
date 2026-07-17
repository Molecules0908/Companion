from app.core.contracts.llm import LLMProvider


class MockLLM(LLMProvider):
    """
    Mock LLM implementation.

    Used for development and testing.
    """

    async def generate(
        self,
        prompt: str,
    ) -> str:

        return "mock response"