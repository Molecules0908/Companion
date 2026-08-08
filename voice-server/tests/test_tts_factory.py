from pathlib import Path

import pytest

from config.settings import TTSSettings
from services.tts.cosyvoice_tts import CosyVoiceTTSProvider
from services.tts.factory import create_tts_provider
from services.tts.mock_tts import MockTTSProvider


def test_factory_uses_mock_by_default():
    assert isinstance(create_tts_provider(TTSSettings()), MockTTSProvider)


def test_factory_creates_cosyvoice_once_with_configured_engine():
    calls = []
    engine = object()

    def engine_factory(settings):
        calls.append(settings)
        return engine

    settings = TTSSettings(
        provider="cosyvoice",
        model_path=Path("external-model"),
        speaker_id="中文女",
        device="cpu",
    )

    provider = create_tts_provider(settings, engine_factory=engine_factory)

    assert isinstance(provider, CosyVoiceTTSProvider)
    assert provider.engine is engine
    assert calls == [settings]


def test_explicit_cosyvoice_failure_does_not_fallback_to_mock():
    settings = TTSSettings(
        provider="cosyvoice",
        model_path=Path("external-model"),
        speaker_id="中文女",
    )

    with pytest.raises(RuntimeError, match="load failed"):
        create_tts_provider(
            settings,
            engine_factory=lambda _settings: (_ for _ in ()).throw(
                RuntimeError("load failed")
            ),
        )
