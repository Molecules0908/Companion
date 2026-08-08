from collections.abc import Callable

from config.settings import TTSSettings
from services.tts.base import TTSProvider
from services.tts.cosyvoice_tts import CosyVoiceTTSProvider
from services.tts.mock_tts import MockTTSProvider


def create_tts_provider(
    settings: TTSSettings,
    *,
    engine_factory: Callable[[TTSSettings], object] | None = None,
) -> TTSProvider:
    if settings.provider == "mock":
        return MockTTSProvider()
    if engine_factory is None:
        from services.tts.cosyvoice_engine import create_cosyvoice_engine

        engine_factory = create_cosyvoice_engine
    return CosyVoiceTTSProvider(
        engine_factory(settings),
        default_speaker_id=settings.speaker_id,
    )
