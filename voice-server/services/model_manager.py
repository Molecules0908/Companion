from collections.abc import Callable
import json
import os
from pathlib import Path
from time import perf_counter
from types import MappingProxyType
from typing import Any

from services.asr.base import (
    ASRConfigurationError,
    ASRModelLoadError,
    ASRModelNotFoundError,
)
from services.asr.model_config import FUNASR_MODEL_CONFIG


MODEL_STATUSES = frozenset({
    "not_found",
    "checking",
    "downloading",
    "loading",
    "ready",
    "error",
})
DOWNLOAD_STATUSES = frozenset({
    "idle",
    "checking",
    "downloading",
    "completed",
    "failed",
    "disabled",
})
REQUIRED_MODEL_COMPONENTS = (
    FUNASR_MODEL_CONFIG.asr_name,
    FUNASR_MODEL_CONFIG.vad_name,
    FUNASR_MODEL_CONFIG.punc_name,
)
MODEL_REVISIONS = MappingProxyType({
    FUNASR_MODEL_CONFIG.asr_name: FUNASR_MODEL_CONFIG.asr_revision,
    FUNASR_MODEL_CONFIG.vad_name: FUNASR_MODEL_CONFIG.vad_revision,
    FUNASR_MODEL_CONFIG.punc_name: FUNASR_MODEL_CONFIG.punc_revision,
})
READY_MANIFEST_NAME = ".companion-model-ready.json"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def _validate_external_data_directory(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if resolved == REPOSITORY_ROOT or REPOSITORY_ROOT in resolved.parents:
        raise ASRConfigurationError(
            "COMPANION_VOICE_DATA_DIR must be outside the project repository"
        )
    return resolved


def resolve_voice_data_directory() -> Path:
    override = os.getenv("COMPANION_VOICE_DATA_DIR")
    if override:
        return _validate_external_data_directory(Path(override))
    if os.name == "nt":
        local_app_data = os.getenv("LOCALAPPDATA")
        root = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    else:
        xdg_data_home = os.getenv("XDG_DATA_HOME")
        root = Path(xdg_data_home) if xdg_data_home else Path.home() / ".local" / "share"
    return _validate_external_data_directory(root / "Companion" / "voice-server")


class ASRModelManager:
    def __init__(
        self,
        *,
        model_name: str = FUNASR_MODEL_CONFIG.asr_name,
        user_data_directory: Path | None = None,
        allow_download: bool = True,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        if model_name != FUNASR_MODEL_CONFIG.asr_name:
            raise ASRConfigurationError(
                f"ASRModelManager requires fixed ASR model "
                f"{FUNASR_MODEL_CONFIG.asr_name}"
            )
        self.model_name = model_name
        data_directory = _validate_external_data_directory(
            user_data_directory or resolve_voice_data_directory()
        )
        self.model_path = (
            data_directory / "models" / "asr" / "funasr" / model_name
        ).resolve()
        self.allow_download = allow_download
        self.model_status = "not_found"
        self.download_status = "idle" if allow_download else "disabled"
        self.model_load_time = 0.0
        self.warmup_time = 0.0
        self.last_inference_time = 0.0
        self._clock = clock

    def model_exists(self) -> bool:
        manifest_path = self.model_path / READY_MANIFEST_NAME
        if not manifest_path.is_file():
            return False
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            return False
        models = manifest.get("models") if isinstance(manifest, dict) else None
        if not isinstance(models, dict) or set(models) != set(REQUIRED_MODEL_COMPONENTS):
            return False
        for component in REQUIRED_MODEL_COMPONENTS:
            entry = models.get(component)
            if not isinstance(entry, dict):
                return False
            relative_path = entry.get("path")
            relative_config = entry.get("config")
            revision = entry.get("revision")
            if not isinstance(relative_path, str) or not isinstance(relative_config, str):
                return False
            if revision != MODEL_REVISIONS[component]:
                return False
            component_path = (self.model_path / relative_path).resolve()
            config_path = (self.model_path / relative_config).resolve()
            if (
                self.model_path not in component_path.parents
                or self.model_path not in config_path.parents
                or not component_path.is_dir()
                or not config_path.is_file()
            ):
                return False
        return True

    def write_ready_manifest(self, model: Any) -> None:
        self.model_path.mkdir(parents=True, exist_ok=True)
        manifest_path = self.model_path / READY_MANIFEST_NAME
        temporary_path = manifest_path.with_suffix(".tmp")
        component_paths = {
            FUNASR_MODEL_CONFIG.asr_name: getattr(model, "model_path", None),
            FUNASR_MODEL_CONFIG.vad_name: self._nested_model_path(model, "vad_kwargs"),
            FUNASR_MODEL_CONFIG.punc_name: self._nested_model_path(model, "punc_kwargs"),
        }
        model_entries = {
            component: self._component_manifest_entry(
                path,
                revision=MODEL_REVISIONS[component],
            )
            for component, path in component_paths.items()
        }
        temporary_path.write_text(
            json.dumps({"models": model_entries}),
            encoding="utf-8",
        )
        temporary_path.replace(manifest_path)

    def provision(
        self,
        *,
        loader: Callable[..., Any],
        warmup: Callable[[Any], None],
    ) -> Any:
        self.model_status = "checking"
        self.download_status = "checking" if self.allow_download else "disabled"
        model_exists = self.model_exists()
        if not model_exists and not self.allow_download:
            self.model_status = "not_found"
            raise ASRModelNotFoundError(
                f"ASR model {self.model_name} was not found in {self.model_path}"
            )

        downloading = not model_exists
        if downloading:
            self.model_status = "downloading"
            self.download_status = "downloading"
            self.model_path.mkdir(parents=True, exist_ok=True)
        else:
            self.model_status = "loading"
            self.download_status = "idle" if self.allow_download else "disabled"

        load_started = self._clock()
        download_completed = False
        try:
            model = loader(
                model_name=self.model_name,
                cache_dir=self.model_path,
                local_files_only=not self.allow_download,
            )
            self.model_load_time = self._elapsed_ms(load_started)
            if downloading:
                self.download_status = "completed"
                download_completed = True
            self.model_status = "loading"

            warmup_started = self._clock()
            warmup(model)
            self.warmup_time = self._elapsed_ms(warmup_started)
            self.write_ready_manifest(model)
            self.model_status = "ready"
            return model
        except ASRModelLoadError:
            self.model_status = "error"
            if downloading and not download_completed:
                self.download_status = "failed"
            raise
        except Exception as error:
            self.model_status = "error"
            if downloading and not download_completed:
                self.download_status = "failed"
            raise ASRModelLoadError(
                f"ASR model provisioning failed: {type(error).__name__}"
            ) from error

    def record_inference_time(self, duration_ms: float) -> None:
        self.last_inference_time = max(0.0, round(float(duration_ms), 3))

    def get_diagnostics(self) -> dict[str, str | bool | float]:
        return {
            "modelName": self.model_name,
            "modelPath": str(self.model_path),
            "modelStatus": self.model_status,
            "downloadEnabled": self.allow_download,
            "downloadStatus": self.download_status,
            "modelLoadTime": self.model_load_time,
            "warmupTime": self.warmup_time,
            "lastInferenceTime": self.last_inference_time,
        }

    def _elapsed_ms(self, started: float) -> float:
        return max(0.0, round((self._clock() - started) * 1_000, 3))

    @staticmethod
    def _nested_model_path(model: Any, attribute: str) -> Any:
        details = getattr(model, attribute, None)
        return details.get("model_path") if isinstance(details, dict) else None

    def _component_manifest_entry(
        self,
        raw_path: Any,
        *,
        revision: str,
    ) -> dict[str, str]:
        if not isinstance(raw_path, (str, os.PathLike)):
            raise ASRModelLoadError("ASR model component path is unavailable")
        component_path = Path(raw_path).resolve()
        if self.model_path not in component_path.parents:
            raise ASRModelLoadError("ASR model component is outside the managed cache")
        config_path = next(
            (
                candidate
                for candidate in (
                    component_path / "config.yaml",
                    component_path / "configuration.json",
                )
                if candidate.is_file()
            ),
            None,
        )
        if config_path is None:
            raise ASRModelLoadError("ASR model component configuration is missing")
        return {
            "path": str(component_path.relative_to(self.model_path)),
            "config": str(config_path.relative_to(self.model_path)),
            "revision": revision,
        }
