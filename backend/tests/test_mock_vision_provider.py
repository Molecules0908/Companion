from app.core.vision.provider import VisionProvider
from app.modules.vision.mock_provider import MockVisionProvider


def accepts_provider(provider: VisionProvider) -> VisionProvider:
    return provider


def test_mock_extracts_normalized_deterministic_embedding():
    provider = MockVisionProvider()

    first = provider.extract_embedding(bytes([0, 128, 255]))
    second = provider.extract_embedding(bytes([0, 128, 255]))

    assert first == (0.0, 128 / 255.0, 1.0)
    assert second == first
    assert accepts_provider(provider) is provider


def test_mock_compare_requires_exact_equality():
    provider = MockVisionProvider()

    assert provider.compare((0.1, 0.2), (0.1, 0.2)) == 1.0
    assert provider.compare((0.1, 0.2), (0.1, 0.3)) == 0.0
