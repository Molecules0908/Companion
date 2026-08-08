from pathlib import Path

import pytest

from config.settings import TTSSettings
from services.tts.errors import TTSConfigurationError


def test_tts_settings_default_to_mock(monkeypatch):
    for name in ("TTS_PROVIDER", "TTS_MODEL_PATH", "TTS_SPEAKER_ID", "TTS_DEVICE"):
        monkeypatch.delenv(name, raising=False)

    settings = TTSSettings.from_environment()

    assert settings.provider == "mock"
    assert settings.model_path is None
    assert settings.speaker_id is None
    assert settings.device == "auto"


def test_explicit_cosyvoice_requires_complete_configuration(tmp_path):
    with pytest.raises(TTSConfigurationError, match="model path"):
        TTSSettings(provider="cosyvoice", speaker_id="speaker")
    with pytest.raises(TTSConfigurationError, match="speaker"):
        TTSSettings(provider="cosyvoice", model_path=tmp_path)


def test_tts_settings_read_explicit_cosyvoice_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("TTS_PROVIDER", "cosyvoice")
    monkeypatch.setenv("TTS_MODEL_PATH", str(tmp_path))
    monkeypatch.setenv("TTS_SPEAKER_ID", "中文女")
    monkeypatch.setenv("TTS_DEVICE", "cpu")

    settings = TTSSettings.from_environment()

    assert settings.model_path == Path(tmp_path)
    assert settings.speaker_id == "中文女"
    assert settings.device == "cpu"


def test_explicit_cosyvoice_environment_requires_device(monkeypatch, tmp_path):
    monkeypatch.setenv("TTS_PROVIDER", "cosyvoice")
    monkeypatch.setenv("TTS_MODEL_PATH", str(tmp_path))
    monkeypatch.setenv("TTS_SPEAKER_ID", "中文女")
    monkeypatch.delenv("TTS_DEVICE", raising=False)

    with pytest.raises(TTSConfigurationError, match="device"):
        TTSSettings.from_environment()


@pytest.mark.parametrize("provider", ["azure", "", "COSY"])
def test_tts_settings_reject_unknown_provider(provider):
    with pytest.raises(TTSConfigurationError, match="provider"):
        TTSSettings(provider=provider)
