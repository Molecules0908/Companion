from typing import Protocol

from app.core.voice import VoiceProfile


class VoiceRepository(Protocol):
    def get_profile(self, voice_id: str) -> VoiceProfile | None: ...

    def save_profile(self, profile: VoiceProfile) -> None: ...
