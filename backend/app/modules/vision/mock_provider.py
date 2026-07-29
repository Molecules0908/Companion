class MockVisionProvider:
    """Deterministic non-model VisionProvider implementation."""

    def extract_embedding(
        self,
        image: bytes,
    ) -> tuple[float, ...]:
        return tuple(value / 255.0 for value in image)

    def compare(
        self,
        embedding1: tuple[float, ...],
        embedding2: tuple[float, ...],
    ) -> float:
        return 1.0 if embedding1 == embedding2 else 0.0
