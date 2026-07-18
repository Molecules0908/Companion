from app.core.config.settings import Settings
from app.core.contracts.llm import LLMProvider
from app.infrastructure.http.client import HTTPClient
from app.plugins.llm.deepseek import DeepSeekLLM
from app.plugins.llm.mock import MockLLM


class LLMFactory:
    """
    Factory for creating LLM providers.
    """

    @staticmethod
    def create(
        provider: str,
        settings: Settings,
        client: HTTPClient,
    ) -> LLMProvider:
        """
        Create LLM provider instance.
        """

        if provider == "deepseek":
            return DeepSeekLLM(
                settings,
                client,
            )

        if provider == "mock":
            return MockLLM()

        raise ValueError(
            f"Unsupported LLM provider: {provider}"
        )