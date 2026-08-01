from collections.abc import Callable
from typing import Any

from config.settings import ASRSettings
from services.asr.base import (
    ASRModelLoadError,
    ASRModelNotFoundError,
    ASRResult,
    ASRService,
)
from services.asr.funasr_asr import FunASRService, resolve_device
from services.asr.mock_asr import MockASRService
from services.model_manager import ASRModelManager


class ASRRuntime:
    def __init__(
        self,
        settings: ASRSettings,
        *,
        funasr_factory: Callable[..., ASRService] = FunASRService,
        device_resolver: Callable[[str], str] = resolve_device,
        model_manager_factory: Callable[..., ASRModelManager] = ASRModelManager,
    ) -> None:
        self.settings = settings
        self._funasr_factory = funasr_factory
        self._device_resolver = device_resolver
        self.model_manager = (
            model_manager_factory(allow_download=settings.allow_download)
            if settings.provider == "funasr"
            else None
        )
        self.service: ASRService | None = None
        self.model_status = "loading"
        self.last_error: ASRModelLoadError | None = None
        self._resolved_device = "cpu" if settings.provider == "mock" else settings.device
        self._initialization_attempted = False

    def initialize(self) -> bool:
        if self.service is not None:
            return True
        if self._initialization_attempted:
            return False
        self._initialization_attempted = True
        self.model_status = "loading"
        try:
            if self.settings.provider == "mock":
                self.service = MockASRService()
                self._resolved_device = "cpu"
            else:
                self._resolved_device = self._device_resolver(self.settings.device)
                service = self._funasr_factory(
                    device=self._resolved_device,
                    model_manager=self.model_manager,
                )
                self.service = service
                self._resolved_device = getattr(service, "device", self.settings.device)
            self.model_status = "ready"
            self.last_error = None
            return True
        except ASRModelLoadError as error:
            self.service = None
            self.model_status = "error"
            self.last_error = error
            return False

    async def transcribe(self, audio: bytes) -> ASRResult:
        if self.service is None and not self.initialize():
            raise self.last_error or ASRModelLoadError("ASR model is unavailable")
        assert self.service is not None
        return await self.service.transcribe(audio)

    def get_diagnostics(self) -> dict[str, str | bool | float]:
        diagnostics: dict[str, str | bool | float] = {
            "asrProvider": self.settings.provider,
            "asrDevice": self._resolved_device,
            "modelStatus": self.model_status,
        }
        if self.settings.provider == "mock":
            diagnostics.update({
                "modelName": "mock",
                "modelPath": "",
                "downloadEnabled": False,
                "downloadStatus": "disabled",
                "modelLoadTime": 0.0,
                "warmupTime": 0.0,
                "lastInferenceTime": 0.0,
            })
            return diagnostics

        service_diagnostics = getattr(self.service, "get_diagnostics", None)
        if callable(service_diagnostics):
            diagnostics.update(service_diagnostics())
        elif self.model_manager is not None:
            diagnostics.update(self.model_manager.get_diagnostics())
        if isinstance(self.last_error, ASRModelNotFoundError):
            diagnostics["modelStatus"] = "not_found"
        elif self.model_status == "error" or diagnostics["modelStatus"] == "not_found":
            diagnostics["modelStatus"] = self.model_status
        return diagnostics


asr_runtime = ASRRuntime(ASRSettings.from_environment())
