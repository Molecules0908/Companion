from typing import Protocol


class VisionProvider(Protocol):
    """Contract for extracting and comparing vision embeddings."""

    def extract_embedding(
        self,
        image: bytes,
    ) -> tuple[float, ...]: ...

    def compare(
        self,
        embedding1: tuple[float, ...],
        embedding2: tuple[float, ...],
    ) -> float: ...
