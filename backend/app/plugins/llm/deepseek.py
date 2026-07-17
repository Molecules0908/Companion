from app.core.contracts.llm import LLMProvider
from app.core.config.settings import Settings
from app.infrastructure.http.client import HTTPClient


class DeepSeekLLM(LLMProvider):
    """
    DeepSeek LLM provider.

    Responsible for communicating with
    DeepSeek model service.
    """

    def __init__(
        self,
        settings: Settings,
        client: HTTPClient,
    ):
        self.settings = settings
        self.client = client

    async def generate(
        self,
        prompt: str,
    ) -> str:
        """
        Generate response from DeepSeek.

        API request implementation
        will be added later.
        """

        return "deepseek response"