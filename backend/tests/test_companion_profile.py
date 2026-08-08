from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    VoiceReference,
)


def test_companion_profile_defaults_are_uuid_and_utc():
    profile = CompanionProfile(
        name="Companion",
        personality="patient, friendly",
        speaking_style="warm",
    )

    assert UUID(profile.companion_id).version == 4
    assert profile.created_at.tzinfo is UTC
    assert profile.updated_at.tzinfo is UTC


def test_companion_profile_is_frozen_and_keyword_only():
    profile = CompanionProfile(
        name="Companion",
        personality="patient",
        speaking_style="warm",
    )

    with pytest.raises(FrozenInstanceError):
        profile.name = "Changed"
    with pytest.raises(TypeError):
        CompanionProfile("Companion", "patient", "warm")


def test_companion_profile_preserves_optional_identity_references() -> None:
    voice_reference = VoiceReference(
        voice_id="test_voice",
        provider="cosyvoice",
    )
    avatar_reference = AvatarReference(avatar_id="momo")

    profile = CompanionProfile(
        name="Momo",
        personality="warm",
        speaking_style="friendly",
        voice_reference=voice_reference,
        avatar_reference=avatar_reference,
    )

    assert profile.voice_reference is voice_reference
    assert profile.avatar_reference is avatar_reference


def test_companion_profile_reference_defaults_are_backward_compatible() -> None:
    profile = CompanionProfile(
        name="Companion",
        personality="patient",
        speaking_style="warm",
    )

    assert profile.voice_reference is None
    assert profile.avatar_reference is None
