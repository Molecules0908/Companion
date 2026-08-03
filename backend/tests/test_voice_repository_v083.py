from app.core.voice import VoiceProfile
from app.modules.voice.profile_provider import VoiceProfileProvider
from app.modules.voice.sqlite_repository import SQLiteVoiceRepository


def test_sqlite_voice_repository_persists_profile_across_instances(tmp_path):
    path = tmp_path / "voice.db"
    profile = VoiceProfile(
        voice_id="voice-1",
        name="Warm voice",
        provider_type="mock",
        language="zh-CN",
        style_config={"tone": "warm"},
    )
    SQLiteVoiceRepository(path).save_profile(profile)

    restored = SQLiteVoiceRepository(path).get_profile("voice-1")

    assert restored == profile
    assert restored.style_config == {"tone": "warm"}


def test_voice_profile_provider_is_read_only_and_supplies_default(tmp_path):
    repository = SQLiteVoiceRepository(tmp_path / "voice.db")
    provider = VoiceProfileProvider(repository)

    assert provider.get_profile("missing") == VoiceProfile.default()
    assert not hasattr(provider, "save_profile")

