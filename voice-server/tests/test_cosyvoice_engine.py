from io import BytesIO
from pathlib import Path
import wave

import pytest

from config.settings import TTSSettings
from services.tts.cosyvoice_engine import (
    CosyVoiceSFTEngine,
    create_cosyvoice_engine,
)
from services.tts.errors import (
    TTSModelLoadError,
    TTSSpeakerError,
    TTSSynthesisError,
)


class FakeTensor:
    def __init__(self, values):
        self.values = values

    def detach(self):
        return self

    def cpu(self):
        return self

    def flatten(self):
        return self

    def tolist(self):
        return self.values


class FakeModel:
    sample_rate = 22050

    def __init__(self):
        self.calls = []

    def list_available_spks(self):
        return ["中文女", "中文男"]

    def inference_sft(self, text, speaker_id, *, stream):
        self.calls.append((text, speaker_id, stream))
        return [
            {"tts_speech": FakeTensor([0.0, 0.5])},
            {"tts_speech": FakeTensor([-0.5, 1.0])},
        ]


def test_engine_uses_only_sft_and_encodes_pcm_wav():
    model = FakeModel()
    engine = CosyVoiceSFTEngine(model, device="cpu")

    audio = engine.synthesize("你好", "中文女")

    assert model.calls == [("你好", "中文女", False)]
    with wave.open(BytesIO(audio), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 22050
        assert wav.getnframes() == 4


def test_engine_rejects_unknown_sft_speaker_before_inference():
    model = FakeModel()
    engine = CosyVoiceSFTEngine(model, device="cpu")

    with pytest.raises(TTSSpeakerError, match="not available"):
        engine.synthesize("你好", "missing")
    assert model.calls == []


def test_engine_wraps_inference_failure():
    class BrokenModel(FakeModel):
        def inference_sft(self, *args, **kwargs):
            raise RuntimeError("GPU out of memory")

    with pytest.raises(TTSSynthesisError, match="inference failed"):
        CosyVoiceSFTEngine(BrokenModel(), device="cuda:0").synthesize(
            "你好", "中文女"
        )


def test_engine_factory_loads_external_model_once(tmp_path):
    calls = []
    model = FakeModel()
    settings = TTSSettings(
        provider="cosyvoice",
        model_path=tmp_path,
        speaker_id="中文女",
        device="cpu",
    )

    engine = create_cosyvoice_engine(
        settings,
        auto_model_factory=lambda **kwargs: calls.append(kwargs) or model,
    )

    assert engine.model is model
    assert calls == [{"model_dir": str(Path(tmp_path))}]


def test_engine_factory_rejects_missing_model_without_downloading(tmp_path):
    missing = tmp_path / "missing"
    settings = TTSSettings(
        provider="cosyvoice",
        model_path=missing,
        speaker_id="中文女",
    )

    with pytest.raises(TTSModelLoadError, match="does not exist"):
        create_cosyvoice_engine(settings, auto_model_factory=lambda **_kwargs: None)
