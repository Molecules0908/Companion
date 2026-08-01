import logging
from time import monotonic

from services.asr.runtime import asr_runtime


logger = logging.getLogger("companion.voice_server")
logger.setLevel(logging.INFO)
_started_at = monotonic()


def get_service_diagnostics() -> dict[str, str | int | float | bool]:
    asr_runtime.initialize()
    return {
        "status": "ok",
        "service": "voice-server",
        "version": "0.64",
        "uptime": max(0, int((monotonic() - _started_at) * 1_000)),
        **asr_runtime.get_diagnostics(),
    }
