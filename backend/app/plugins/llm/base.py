from abc import ABC, abstractmethod


class LLMPlugin(ABC):
    """
    Base interface for all LLM providers.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
    ) -> str:
        """
        Generate response from prompt.
        """
        pass