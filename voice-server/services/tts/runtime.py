from collections.abc import Callable
from threading import Lock

from config.settings import TTSSettings
from services.tts.base import TTSProvider
from services.tts.errors import TTSError
from services.tts.factory import create_tts_provider


class TTSRuntime:
    """Own exactly one configured TTS provider for the server process."""

    def __init__(
        self,
        settings: TTSSettings | None,
        *,
        provider_factory: Callable[[TTSSettings], TTSProvider] = create_tts_provider,
        initial_error: TTSError | None = None,
    ) -> None:
        self.settings = settings
        self._provider_factory = provider_factory
        self._provider: TTSProvider | None = None
        self._error = initial_error
        self._initialized = initial_error is not None
        self._lock = Lock()

    @classmethod
    def from_environment(cls) -> "TTSRuntime":
        try:
            return cls(TTSSettings.from_environment())
        except TTSError as error:
            return cls(None, initial_error=error)

    def initialize(self) -> TTSProvider:
        with self._lock:
            if self._error is not None:
                raise self._error
            if self._provider is not None:
                return self._provider
            if self.settings is None:
                raise RuntimeError("TTS settings are unavailable")
            try:
                self._provider = self._provider_factory(self.settings)
            except TTSError as error:
                self._error = error
                self._initialized = True
                raise
            self._initialized = True
            return self._provider

    def get_provider(self) -> TTSProvider:
        return self.initialize()
