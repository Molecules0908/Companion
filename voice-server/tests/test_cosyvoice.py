"""CosyVoice2 zero-shot provider tests and manual hardware entry point."""

from __future__ import annotations

from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import wave

import pytest


MODEL_DIR = Path("D:/Projects/AI/Models/CosyVoice2-0.5B")
COSYVOICE_REPOSITORY = Path("D:/Projects/AI/CosyVoice")
VOICE_SERVER_ROOT = Path(__file__).resolve().parents[1]
PROMPT_AUDIO = COSYVOICE_REPOSITORY / "asset/zero_shot_prompt.wav"
PROMPT_TEXT = "希望你以后能够做的比我还好呦。"
GENERATED_TEXT = "你好呀，今天辛苦了，希望你有一个愉快的晚上。我会一直陪伴你的。"


class FakeTensor:
    def __init__(self, values: list[float]) -> None:
        self._values = values

    def detach(self) -> "FakeTensor":
        return self

    def cpu(self) -> "FakeTensor":
        return self

    def flatten(self) -> "FakeTensor":
        return self

    def tolist(self) -> list[float]:
        return self._values


class FakeCosyVoice2:
    sample_rate = 22050

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, bool]] = []

    def inference_zero_shot(
        self,
        text: str,
        prompt_text: str,
        prompt_audio: str,
        *,
        stream: bool,
    ):
        self.calls.append((text, prompt_text, prompt_audio, stream))
        yield {"tts_speech": FakeTensor([0.0, 0.5])}
        yield {"tts_speech": FakeTensor([-0.5, 0.25])}


def test_cosyvoice_provider_module_exists() -> None:
    if find_spec("providers") is None:
        pytest.fail("CosyVoice provider package is missing")
    assert find_spec("providers.cosyvoice_provider") is not None


def test_generate_uses_zero_shot_and_writes_default_wav(
    monkeypatch, tmp_path
) -> None:
    if find_spec("providers") is None:
        pytest.fail("CosyVoice provider package is missing")
    from providers import cosyvoice_provider as provider_module

    model = FakeCosyVoice2()
    monkeypatch.setattr(provider_module, "_load_auto_model", lambda _path: model)
    monkeypatch.setattr(provider_module, "OUTPUT_ROOT", tmp_path.resolve())
    provider = provider_module.CosyVoiceProvider(MODEL_DIR)

    output_path = Path(
        provider.generate(GENERATED_TEXT, PROMPT_AUDIO, PROMPT_TEXT)
    )

    assert output_path.is_absolute()
    assert output_path.parent == tmp_path / "default"
    assert output_path.suffix == ".wav"
    assert model.calls == [
        (GENERATED_TEXT, PROMPT_TEXT, str(PROMPT_AUDIO), False)
    ]
    with wave.open(str(output_path), "rb") as generated_wav:
        assert generated_wav.getnchannels() == 1
        assert generated_wav.getsampwidth() == 2
        assert generated_wav.getframerate() == 22050
        assert generated_wav.getnframes() == 4


def test_generate_bypasses_torchcodec_for_prompt_audio(
    monkeypatch, tmp_path
) -> None:
    from providers import cosyvoice_provider as provider_module

    def torchcodec_loader(*_args, **_kwargs):
        raise ImportError("TorchCodec is required for load_with_torchcodec")

    frontend_module = SimpleNamespace(load_wav=torchcodec_loader)

    class AudioLoadingModel(FakeCosyVoice2):
        def inference_zero_shot(
            self,
            text: str,
            prompt_text: str,
            prompt_audio: str,
            *,
            stream: bool,
        ):
            loaded = frontend_module.load_wav(prompt_audio, 24000)
            assert loaded.shape[0] == 1
            yield from super().inference_zero_shot(
                text, prompt_text, prompt_audio, stream=stream
            )

    monkeypatch.setattr(
        provider_module, "_load_auto_model", lambda _path: AudioLoadingModel()
    )
    monkeypatch.setattr(
        provider_module,
        "OUTPUT_ROOT",
        tmp_path.resolve(),
    )
    monkeypatch.setattr(
        provider_module,
        "_get_cosyvoice_frontend_module",
        lambda: frontend_module,
        raising=False,
    )

    output_path = Path(
        provider_module.CosyVoiceProvider(MODEL_DIR).generate(
            GENERATED_TEXT, PROMPT_AUDIO, PROMPT_TEXT
        )
    )

    assert output_path.is_file()
    assert frontend_module.load_wav is torchcodec_loader


def test_generate_resolves_voice_id_through_voice_manager(
    monkeypatch, tmp_path
) -> None:
    from providers import cosyvoice_provider as provider_module

    model = FakeCosyVoice2()

    class FakeVoiceManager:
        def __init__(self, voices_dir) -> None:
            assert Path(voices_dir).name == "voices"

        def get_voice(self, voice_id: str):
            assert voice_id == "default"
            return {
                "id": "default",
                "name": "Default",
                "description": "default voice",
                "prompt_audio": str(PROMPT_AUDIO),
                "prompt_text": PROMPT_TEXT,
            }

    monkeypatch.setattr(provider_module, "_load_auto_model", lambda _path: model)
    monkeypatch.setattr(
        provider_module, "VoiceManager", FakeVoiceManager, raising=False
    )
    monkeypatch.setattr(
        provider_module,
        "OUTPUT_ROOT",
        tmp_path.resolve(),
    )

    output_path = provider_module.CosyVoiceProvider(MODEL_DIR).generate(
        GENERATED_TEXT, voice_id="default"
    )

    assert Path(output_path).is_file()
    assert model.calls == [
        (GENERATED_TEXT, PROMPT_TEXT, str(PROMPT_AUDIO), False)
    ]


def test_generate_uses_unique_output_directories_for_voice_ids(
    monkeypatch, tmp_path
) -> None:
    from providers import cosyvoice_provider as provider_module

    model = FakeCosyVoice2()

    class FakeVoiceManager:
        def __init__(self, _voices_dir) -> None:
            pass

        def get_voice(self, voice_id: str):
            return {
                "id": voice_id,
                "name": voice_id,
                "description": voice_id,
                "prompt_audio": str(PROMPT_AUDIO),
                "prompt_text": f"{voice_id} prompt",
            }

    monkeypatch.setattr(provider_module, "_load_auto_model", lambda _path: model)
    monkeypatch.setattr(provider_module, "VoiceManager", FakeVoiceManager)
    monkeypatch.setattr(provider_module, "OUTPUT_ROOT", tmp_path.resolve())
    provider = provider_module.CosyVoiceProvider(MODEL_DIR)

    default_path = Path(provider.generate(GENERATED_TEXT, voice_id="default"))
    test_path = Path(provider.generate(GENERATED_TEXT, voice_id="test_voice"))
    another_default = Path(
        provider.generate(GENERATED_TEXT, voice_id="default")
    )

    assert default_path.parent.name == "default"
    assert test_path.parent.name == "test_voice"
    assert default_path != another_default


def main() -> None:
    if str(VOICE_SERVER_ROOT) not in sys.path:
        sys.path.insert(0, str(VOICE_SERVER_ROOT))
    if str(COSYVOICE_REPOSITORY) not in sys.path:
        sys.path.insert(0, str(COSYVOICE_REPOSITORY))
    from providers.cosyvoice_provider import CosyVoiceProvider

    provider = CosyVoiceProvider(MODEL_DIR)
    output_path = provider.generate(GENERATED_TEXT, voice_id="default")
    print(f"Generated WAV: {output_path}")


if __name__ == "__main__":
    main()
