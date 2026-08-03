from app.core.voice import VoiceProfile
from app.modules.voice.repository import VoiceRepository


class VoiceProfileProvider:
    def __init__(self, repository: VoiceRepository) -> None:
        self._repository = repository

    def get_profile(self, voice_id: str = "default") -> VoiceProfile:
        return self._repository.get_profile(voice_id) or VoiceProfile.default()
