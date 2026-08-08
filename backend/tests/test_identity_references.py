from dataclasses import FrozenInstanceError

import pytest

from app.core.companion.references import AvatarReference, VoiceReference


def test_voice_reference_is_immutable_and_normalizes_fields() -> None:
    reference = VoiceReference(
        voice_id=" test_voice ",
        provider=" cosyvoice ",
    )

    assert reference.voice_id == "test_voice"
    assert reference.provider == "cosyvoice"
    with pytest.raises(FrozenInstanceError):
        reference.voice_id = "changed"


@pytest.mark.parametrize(
    ("voice_id", "provider", "field"),
    [
        ("", "cosyvoice", "voice_id"),
        ("default", "   ", "provider"),
    ],
)
def test_voice_reference_rejects_empty_fields(
    voice_id: str,
    provider: str,
    field: str,
) -> None:
    with pytest.raises(ValueError, match=field):
        VoiceReference(voice_id=voice_id, provider=provider)


def test_avatar_reference_is_immutable_and_normalizes_avatar_id() -> None:
    reference = AvatarReference(avatar_id=" momo ")

    assert reference.avatar_id == "momo"
    with pytest.raises(FrozenInstanceError):
        reference.avatar_id = "changed"


def test_avatar_reference_rejects_empty_avatar_id() -> None:
    with pytest.raises(ValueError, match="avatar_id"):
        AvatarReference(avatar_id=" ")
