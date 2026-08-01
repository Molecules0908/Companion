from pathlib import Path
import asyncio
from dataclasses import FrozenInstanceError
import threading
import time

import pytest

from config.settings import ASRSettings
from services.asr.base import (
    ASRAudioError,
    ASRConfigurationError,
    ASRInferenceError,
    ASRModelLoadError,
    ASRModelNotFoundError,
)
from services.asr.funasr_asr import FunASRService, resolve_device
from services.asr.model_config import (
    ASR_MODEL_NAME,
    ASR_MODEL_REVISION,
    FUNASR_MODEL_CONFIG,
    PUNC_MODEL_NAME,
    PUNC_MODEL_REVISION,
    VAD_MODEL_NAME,
    VAD_MODEL_REVISION,
)
from services.asr.mock_asr import MockASRService
from services.asr.runtime import ASRRuntime
from services.model_manager import ASRModelManager


def add_model_metadata(model, manager: ASRModelManager):
    paths = {}
    for component in ("paraformer-zh", "fsmn-vad", "ct-punc"):
        component_path = manager.model_path / component
        component_path.mkdir(parents=True, exist_ok=True)
        (component_path / "config.yaml").write_text(
            f"model: {component}",
            encoding="utf-8",
        )
        paths[component] = component_path
    model.model_path = str(paths["paraformer-zh"])
    model.vad_kwargs = {"model_path": str(paths["fsmn-vad"])}
    model.punc_kwargs = {"model_path": str(paths["ct-punc"])}
    return model


def test_funasr_model_config_is_fixed_and_immutable() -> None:
    assert ASR_MODEL_NAME == "paraformer-zh"
    assert ASR_MODEL_REVISION == "v2.0.4"
    assert VAD_MODEL_NAME == "fsmn-vad"
    assert VAD_MODEL_REVISION == "v2.0.4"
    assert PUNC_MODEL_NAME == "ct-punc"
    assert PUNC_MODEL_REVISION == "v2.0.4"

    with pytest.raises(FrozenInstanceError):
        FUNASR_MODEL_CONFIG.asr_revision = "master"


@pytest.mark.anyio
async def test_mock_asr_implements_result_contract() -> None:
    result = await MockASRService().transcribe(b"audio")

    assert result == {"text": "mock voice input"}


@pytest.mark.parametrize("provider", ["mock", "funasr"])
def test_settings_accept_supported_providers(provider: str) -> None:
    assert ASRSettings(provider=provider).provider == provider


def test_settings_rejects_unknown_provider() -> None:
    with pytest.raises(ASRConfigurationError, match="Unsupported ASR provider"):
        ASRSettings(provider="unknown")


def test_settings_reads_provider_and_device_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("COMPANION_ASR_PROVIDER", "FUNASR")
    monkeypatch.setenv("COMPANION_ASR_DEVICE", "CUDA:0")

    assert ASRSettings.from_environment() == ASRSettings(
        provider="funasr",
        device="cuda:0",
    )


def test_settings_reads_audio_size_limit_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("COMPANION_ASR_MAX_AUDIO_BYTES", "4096")

    assert ASRSettings.from_environment().max_audio_bytes == 4096


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("false", False), ("0", False)],
)
def test_settings_reads_download_policy(monkeypatch, value: str, expected: bool) -> None:
    monkeypatch.setenv("COMPANION_ASR_ALLOW_DOWNLOAD", value)

    assert ASRSettings.from_environment().allow_download is expected


def test_settings_rejects_invalid_download_policy(monkeypatch) -> None:
    monkeypatch.setenv("COMPANION_ASR_ALLOW_DOWNLOAD", "sometimes")

    with pytest.raises(ASRConfigurationError, match="ALLOW_DOWNLOAD"):
        ASRSettings.from_environment()


@pytest.mark.parametrize("device", ["auto", "cpu", "cuda:0"])
def test_settings_accept_supported_devices(device: str) -> None:
    assert ASRSettings(device=device).device == device


def test_auto_device_uses_cuda_only_when_available() -> None:
    assert resolve_device("auto", cuda_available=lambda: True) == "cuda:0"
    assert resolve_device("auto", cuda_available=lambda: False) == "cpu"


def test_explicit_cuda_fails_when_unavailable() -> None:
    with pytest.raises(ASRModelLoadError, match="CUDA device cuda:0 is unavailable"):
        resolve_device("cuda:0", cuda_available=lambda: False)


@pytest.mark.anyio
async def test_funasr_loads_model_once_and_reuses_it(tmp_path: Path) -> None:
    created = []
    manager = ASRModelManager(user_data_directory=tmp_path)

    class Model:
        def generate(self, *, input: str, **_kwargs):
            if Path(input).suffix != ".wav":
                assert Path(input).read_bytes() == b"\x1a\x45\xdf\xa3audio"
            return [{"text": "recognized"}]

    def model_factory(**kwargs):
        created.append(kwargs)
        return add_model_metadata(Model(), manager)

    service = FunASRService(
        device="cpu",
        model_factory=model_factory,
        cuda_available=lambda: False,
        temp_directory=tmp_path,
        model_manager=manager,
    )

    webm_audio = b"\x1a\x45\xdf\xa3audio"
    assert await service.transcribe(webm_audio) == {"text": "recognized"}
    assert await service.transcribe(webm_audio) == {"text": "recognized"}
    assert len(created) == 1
    assert created[0]["device"] == "cpu"
    assert created[0]["model"] == "paraformer-zh"
    assert created[0]["model_revision"] == "v2.0.4"
    assert created[0]["vad_model"] == "fsmn-vad"
    assert created[0]["vad_model_revision"] == "v2.0.4"
    assert created[0]["punc_model"] == "ct-punc"
    assert created[0]["punc_model_revision"] == "v2.0.4"
    assert not any(path.is_file() for path in tmp_path.iterdir())


@pytest.mark.anyio
async def test_funasr_rejects_empty_audio(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)
    class Model:
        def generate(self, **_kwargs):
            return [{"text": ""}]

    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    with pytest.raises(ASRAudioError, match="Audio payload is empty"):
        await service.transcribe(b"")


def test_funasr_wraps_model_loading_failure(tmp_path: Path) -> None:
    def fail(**_kwargs):
        raise OSError("download failed")

    with pytest.raises(ASRModelLoadError, match="OSError"):
        FunASRService(
            device="cpu",
            model_factory=fail,
            cuda_available=lambda: False,
            model_manager=ASRModelManager(user_data_directory=tmp_path),
        )


def test_funasr_provisions_and_warms_model_once(tmp_path: Path) -> None:
    generated_paths = []

    class Model:
        def generate(self, *, input: str, **_kwargs):
            generated_paths.append(Path(input))
            return [{"text": ""}]

    manager = ASRModelManager(user_data_directory=tmp_path)
    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    assert service.model_manager is manager
    assert manager.model_status == "ready"
    assert len(generated_paths) == 1
    assert generated_paths[0].suffix == ".wav"
    assert manager.warmup_time >= 0


@pytest.mark.anyio
async def test_funasr_records_last_inference_time(tmp_path: Path) -> None:
    times = iter([1.0, 1.01, 2.0, 2.01, 3.0, 3.05])

    class Model:
        def generate(self, **_kwargs):
            return [{"text": "recognized"}]

    manager = ASRModelManager(
        user_data_directory=tmp_path,
        clock=lambda: next(times),
    )
    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
        clock=lambda: next(times),
    )

    await service.transcribe(b"\x1a\x45\xdf\xa3audio")
    assert manager.last_inference_time == 50.0


@pytest.mark.anyio
async def test_funasr_rejects_invalid_model_result(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)
    class Model:
        def generate(self, *, input: str, **_kwargs):
            if Path(input).suffix == ".wav":
                return [{"text": ""}]
            return []

    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    with pytest.raises(ASRInferenceError, match="invalid result"):
        await service.transcribe(b"\x1a\x45\xdf\xa3audio")


@pytest.mark.anyio
async def test_funasr_maps_decoder_value_error_to_audio_error(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)
    class Model:
        def generate(self, *, input: str, **_kwargs):
            if Path(input).suffix == ".wav" and Path(input).stat().st_size > 100:
                return [{"text": ""}]
            raise ValueError("unsupported container")

    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    with pytest.raises(ASRAudioError, match="audio format"):
        await service.transcribe(b"RIFF\x00\x00\x00\x00WAVEaudio")


@pytest.mark.parametrize(
    ("audio", "expected_suffix"),
    [
        (b"RIFF\x00\x00\x00\x00WAVEaudio", ".wav"),
        (b"\x1a\x45\xdf\xa3audio", ".webm"),
        (b"ID3audio", ".mp3"),
    ],
)
@pytest.mark.anyio
async def test_funasr_preserves_detected_audio_format(
    audio: bytes,
    expected_suffix: str,
    tmp_path: Path,
) -> None:
    seen_suffixes = []
    manager = ASRModelManager(user_data_directory=tmp_path)

    class Model:
        def generate(self, *, input: str, **_kwargs):
            seen_suffixes.append(Path(input).suffix)
            return [{"text": "recognized"}]

    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    await service.transcribe(audio)
    assert seen_suffixes[-1] == expected_suffix


@pytest.mark.anyio
async def test_funasr_serializes_shared_model_inference(tmp_path: Path) -> None:
    active = 0
    maximum_active = 0
    counter_lock = threading.Lock()
    manager = ASRModelManager(user_data_directory=tmp_path)

    class Model:
        def generate(self, **_kwargs):
            nonlocal active, maximum_active
            with counter_lock:
                active += 1
                maximum_active = max(maximum_active, active)
            time.sleep(0.02)
            with counter_lock:
                active -= 1
            return [{"text": "recognized"}]

    service = FunASRService(
        device="cpu",
        model_factory=lambda **_kwargs: add_model_metadata(Model(), manager),
        cuda_available=lambda: False,
        model_manager=manager,
    )

    await asyncio.gather(
        service.transcribe(b"\x1a\x45\xdf\xa3first"),
        service.transcribe(b"\x1a\x45\xdf\xa3second"),
    )
    assert maximum_active == 1


def test_runtime_selects_mock_provider() -> None:
    runtime = ASRRuntime(ASRSettings(provider="mock", device="auto"))

    assert runtime.initialize() is True
    assert isinstance(runtime.service, MockASRService)
    assert runtime.get_diagnostics() == {
        "asrProvider": "mock",
        "asrDevice": "cpu",
        "modelStatus": "ready",
        "modelName": "mock",
        "modelPath": "",
        "downloadEnabled": False,
        "downloadStatus": "disabled",
        "modelLoadTime": 0.0,
        "warmupTime": 0.0,
        "lastInferenceTime": 0.0,
    }


def test_runtime_selects_funasr_provider() -> None:
    created = []

    class Service:
        device = "cuda:0"

    runtime = ASRRuntime(
        ASRSettings(provider="funasr", device="auto"),
        funasr_factory=lambda **kwargs: created.append(kwargs) or Service(),
        device_resolver=lambda _device: "cuda:0",
    )

    assert runtime.initialize() is True
    assert created[0]["device"] == "cuda:0"
    assert isinstance(created[0]["model_manager"], ASRModelManager)
    assert runtime.get_diagnostics()["asrDevice"] == "cuda:0"


def test_runtime_reports_model_loading_error_without_crashing() -> None:
    def fail(**_kwargs):
        raise ASRModelLoadError("model unavailable")

    runtime = ASRRuntime(
        ASRSettings(provider="funasr", device="cuda:0"),
        funasr_factory=fail,
    )

    assert runtime.initialize() is False
    assert runtime.service is None
    assert runtime.get_diagnostics() == {
        "asrProvider": "funasr",
        "asrDevice": "cuda:0",
        "modelStatus": "error",
        "modelName": "paraformer-zh",
        "modelPath": str(runtime.model_manager.model_path),
        "downloadEnabled": True,
        "downloadStatus": "idle",
        "modelLoadTime": 0.0,
        "warmupTime": 0.0,
        "lastInferenceTime": 0.0,
    }


@pytest.mark.anyio
async def test_runtime_does_not_reload_failed_model_for_each_request() -> None:
    attempts = 0

    def fail(**_kwargs):
        nonlocal attempts
        attempts += 1
        raise ASRModelLoadError("model unavailable")

    runtime = ASRRuntime(
        ASRSettings(provider="funasr", device="cpu"),
        funasr_factory=fail,
    )

    for _ in range(2):
        with pytest.raises(ASRModelLoadError, match="model unavailable"):
            await runtime.transcribe(b"audio")
    assert attempts == 1


def test_runtime_preserves_offline_not_found_diagnostics(tmp_path: Path) -> None:
    runtime = ASRRuntime(
        ASRSettings(provider="funasr", device="cpu", allow_download=False),
        model_manager_factory=lambda **kwargs: ASRModelManager(
            user_data_directory=tmp_path,
            **kwargs,
        ),
    )

    assert runtime.initialize() is False
    assert isinstance(runtime.last_error, ASRModelNotFoundError)
    assert runtime.get_diagnostics()["modelStatus"] == "not_found"
