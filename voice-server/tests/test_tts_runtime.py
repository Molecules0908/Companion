import pytest

from config.settings import TTSSettings
from services.tts.errors import TTSModelLoadError
from services.tts.runtime import TTSRuntime


def test_tts_runtime_initializes_provider_only_once():
    provider = object()
    calls = []
    runtime = TTSRuntime(
        TTSSettings(),
        provider_factory=lambda settings: calls.append(settings) or provider,
    )

    assert runtime.initialize() is provider
    assert runtime.initialize() is provider
    assert runtime.get_provider() is provider
    assert len(calls) == 1


def test_tts_runtime_preserves_explicit_cosyvoice_failure_without_fallback(tmp_path):
    error = TTSModelLoadError("model failed")
    calls = []
    runtime = TTSRuntime(
        TTSSettings(
            provider="cosyvoice",
            model_path=tmp_path,
            speaker_id="中文女",
        ),
        provider_factory=lambda _settings: calls.append("cosyvoice") or (_ for _ in ()).throw(error),
    )

    with pytest.raises(TTSModelLoadError, match="model failed"):
        runtime.initialize()
    with pytest.raises(TTSModelLoadError, match="model failed"):
        runtime.get_provider()
    assert calls == ["cosyvoice"]
