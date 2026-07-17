from app.core.contracts.llm import LLMProvider
from app.core.config.settings import Settings


class DeepSeekLLM(LLMProvider):
    """
    DeepSeek LLM provider.
    """

    def __init__(
        self,
        settings: Settings,
    ):
        self.settings = settings


    async def generate(
        self,
        prompt: str,
    ) -> str:
        """
        Generate response.

        API call will be implemented later.
        """

        return "deepseek response"