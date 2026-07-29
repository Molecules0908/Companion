from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.companion import CompanionProfile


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
