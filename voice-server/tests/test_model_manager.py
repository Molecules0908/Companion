from pathlib import Path
from types import SimpleNamespace
import json

import pytest

from services.asr.base import ASRConfigurationError, ASRModelLoadError
from services.model_manager import (
    ASRModelManager,
    MODEL_REVISIONS,
    resolve_voice_data_directory,
)


def cached_model(manager: ASRModelManager):
    paths = {}
    for component in ("paraformer-zh", "fsmn-vad", "ct-punc"):
        component_path = manager.model_path / component
        component_path.mkdir(parents=True, exist_ok=True)
        (component_path / "config.yaml").write_text(
            f"model: {component}",
            encoding="utf-8",
        )
        paths[component] = component_path
    return SimpleNamespace(
        model_path=str(paths["paraformer-zh"]),
        vad_kwargs={"model_path": str(paths["fsmn-vad"])},
        punc_kwargs={"model_path": str(paths["ct-punc"])},
    )


def test_model_path_is_built_under_user_data_directory(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)

    assert manager.model_path == (
        tmp_path / "models" / "asr" / "funasr" / "paraformer-zh"
    )
    assert not manager.model_path.exists()


def test_model_revision_mapping_is_immutable() -> None:
    with pytest.raises(TypeError):
        MODEL_REVISIONS["paraformer-zh"] = "master"


def test_model_manager_rejects_model_name_outside_fixed_config(
    tmp_path: Path,
) -> None:
    with pytest.raises(ASRConfigurationError, match="fixed ASR model"):
        ASRModelManager(
            model_name="another-model",
            user_data_directory=tmp_path,
        )


def test_default_data_directory_is_outside_project(monkeypatch, tmp_path: Path) -> None:
    local_app_data = tmp_path / "LocalAppData"
    monkeypatch.setenv("LOCALAPPDATA", str(local_app_data))
    monkeypatch.delenv("COMPANION_VOICE_DATA_DIR", raising=False)

    assert resolve_voice_data_directory() == (
        local_app_data / "Companion" / "voice-server"
    )


def test_data_directory_can_be_overridden(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("COMPANION_VOICE_DATA_DIR", str(tmp_path))

    assert resolve_voice_data_directory() == tmp_path.resolve()


def test_data_directory_rejects_repository_path(monkeypatch) -> None:
    repository_root = Path(__file__).resolve().parents[2]
    monkeypatch.setenv(
        "COMPANION_VOICE_DATA_DIR",
        str(repository_root / "voice-server" / ".user_data"),
    )

    with pytest.raises(ASRConfigurationError, match="outside the project repository"):
        resolve_voice_data_directory()


def test_offline_missing_model_stays_not_found(tmp_path: Path) -> None:
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=False,
    )

    with pytest.raises(ASRModelLoadError, match="not found"):
        manager.provision(loader=lambda **_kwargs: object(), warmup=lambda _model: None)

    assert manager.model_status == "not_found"
    assert manager.download_status == "disabled"


def test_existing_model_loads_without_download(tmp_path: Path) -> None:
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=False,
    )
    cached = cached_model(manager)
    manager.write_ready_manifest(cached)
    calls = []

    model = manager.provision(
        loader=lambda **kwargs: calls.append(kwargs) or cached,
        warmup=lambda _model: None,
    )

    assert model is not None
    assert calls == [{
        "model_name": "paraformer-zh",
        "cache_dir": manager.model_path,
        "local_files_only": True,
    }]
    assert manager.model_status == "ready"
    assert manager.download_status == "disabled"


def test_partial_cache_without_model_config_is_not_available(tmp_path: Path) -> None:
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=False,
    )
    manager.model_path.mkdir(parents=True)
    (manager.model_path / "partial.bin").write_bytes(b"incomplete")

    with pytest.raises(ASRModelLoadError, match="not found"):
        manager.provision(loader=lambda **_kwargs: object(), warmup=lambda _model: None)

    assert manager.model_status == "not_found"


def test_incomplete_manifest_is_not_available(tmp_path: Path) -> None:
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=False,
    )
    manager.model_path.mkdir(parents=True)
    (manager.model_path / ".companion-model-ready.json").write_text(
        '{"models":["paraformer-zh"]}',
        encoding="utf-8",
    )

    with pytest.raises(ASRModelLoadError, match="not found"):
        manager.provision(loader=lambda **_kwargs: object(), warmup=lambda _model: None)


def test_manifest_is_invalid_when_component_file_is_removed(tmp_path: Path) -> None:
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=False,
    )
    cached = cached_model(manager)
    manager.write_ready_manifest(cached)
    (Path(cached.vad_kwargs["model_path"]) / "config.yaml").unlink()

    assert manager.model_exists() is False


def test_ready_manifest_records_all_fixed_model_revisions(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)
    manager.write_ready_manifest(cached_model(manager))

    manifest = json.loads(
        (manager.model_path / ".companion-model-ready.json").read_text(
            encoding="utf-8"
        )
    )

    assert manifest["models"]["paraformer-zh"]["revision"] == "v2.0.4"
    assert manifest["models"]["fsmn-vad"]["revision"] == "v2.0.4"
    assert manifest["models"]["ct-punc"]["revision"] == "v2.0.4"
    assert manager.model_exists() is True


@pytest.mark.parametrize("component", ["paraformer-zh", "fsmn-vad", "ct-punc"])
def test_ready_manifest_rejects_mismatched_model_revision(
    component: str,
    tmp_path: Path,
) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path)
    manager.write_ready_manifest(cached_model(manager))
    manifest_path = manager.model_path / ".companion-model-ready.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["models"][component]["revision"] = "master"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    assert manager.model_exists() is False


def test_missing_model_uses_download_enabled_loader(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path, allow_download=True)
    calls = []

    manager.provision(
        loader=lambda **kwargs: calls.append(kwargs) or cached_model(manager),
        warmup=lambda _model: None,
    )

    assert calls == [{
        "model_name": "paraformer-zh",
        "cache_dir": manager.model_path,
        "local_files_only": False,
    }]
    assert manager.download_status == "completed"
    assert manager.model_status == "ready"


def test_download_failure_sets_error_state(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path, allow_download=True)

    def fail(**_kwargs):
        raise OSError("network unavailable")

    with pytest.raises(ASRModelLoadError, match="OSError"):
        manager.provision(loader=fail, warmup=lambda _model: None)

    assert manager.model_status == "error"
    assert manager.download_status == "failed"


def test_warmup_failure_keeps_completed_download_status(tmp_path: Path) -> None:
    manager = ASRModelManager(user_data_directory=tmp_path, allow_download=True)

    def fail_warmup(_model):
        raise RuntimeError("warmup failed")

    with pytest.raises(ASRModelLoadError, match="RuntimeError"):
        manager.provision(
            loader=lambda **_kwargs: cached_model(manager),
            warmup=fail_warmup,
        )

    assert manager.model_status == "error"
    assert manager.download_status == "completed"


def test_model_manager_records_load_warmup_and_inference_times(tmp_path: Path) -> None:
    times = iter([1.0, 1.125, 2.0, 2.025])
    manager = ASRModelManager(
        user_data_directory=tmp_path,
        allow_download=True,
        clock=lambda: next(times),
    )

    manager.provision(
        loader=lambda **_kwargs: cached_model(manager),
        warmup=lambda _model: None,
    )
    manager.record_inference_time(42.75)
    diagnostics = manager.get_diagnostics()

    assert diagnostics["modelLoadTime"] == 125.0
    assert diagnostics["warmupTime"] == 25.0
    assert diagnostics["lastInferenceTime"] == 42.75
    assert diagnostics["modelName"] == "paraformer-zh"
    assert diagnostics["modelPath"] == str(manager.model_path)
    assert diagnostics["downloadEnabled"] is True
