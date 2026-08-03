from typing import Protocol, runtime_checkable


@runtime_checkable
class TTSProvider(Protocol):
    """Replaceable text-to-speech provider contract."""

    async def synthesize(self, text: str) -> bytes: ...
