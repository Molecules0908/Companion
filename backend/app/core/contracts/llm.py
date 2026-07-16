from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """
    Abstract contract for language model providers.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
    ) -> str:
        """
        Generate a response.
        """
        pass