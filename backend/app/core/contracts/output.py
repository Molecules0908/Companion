from abc import ABC, abstractmethod


class OutputAdapter(ABC):
    """
    Abstract contract for output channels.
    """

    @abstractmethod
    async def send(
        self,
        content: str,
    ) -> None:
        """
        Deliver generated output.
        """
        pass