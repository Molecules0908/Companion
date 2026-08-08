import pytest

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    VoiceReference,
)
from app.modules.companion.identity import (
    IdentityNotFoundError,
    IdentityResolver,
    ResolvedIdentity,
)
from app.modules.personality.context import PersonalityContextBuilder


class InMemoryCompanionStore:
    def __init__(self, profiles: tuple[CompanionProfile, ...] = ()) -> None:
        self.profiles = {profile.companion_id: profile for profile in profiles}

    def get(self, companion_id: str) -> CompanionProfile | None:
        return self.profiles.get(companion_id)


class RecordingPersonalityBuilder(PersonalityContextBuilder):
    def __init__(self) -> None:
        self.profiles: list[CompanionProfile] = []

    def build(self, profile: CompanionProfile):
        self.profiles.append(profile)
        return super().build(profile)


def test_resolve_builds_complete_runtime_identity_from_profile() -> None:
    voice_reference = VoiceReference(
        voice_id="test_voice",
        provider="cosyvoice",
    )
    avatar_reference = AvatarReference(avatar_id="momo")
    profile = CompanionProfile(
        companion_id="momo",
        name="Momo",
        personality="warm and lively",
        speaking_style="friendly",
        behavior_rules=("Be encouraging",),
        voice_reference=voice_reference,
        avatar_reference=avatar_reference,
    )
    builder = RecordingPersonalityBuilder()
    resolver = IdentityResolver(
        InMemoryCompanionStore((profile,)),
        personality_builder=builder,
    )

    identity = resolver.resolve("momo")

    assert isinstance(identity, ResolvedIdentity)
    assert identity.companion_id == profile.companion_id
    assert identity.profile is profile
    assert builder.profiles == [profile]
    assert identity.personality == PersonalityContextBuilder().build(profile)
    assert identity.voice_reference is voice_reference
    assert identity.avatar_reference is avatar_reference
    assert identity.behavior_rules == ("Be encouraging",)


def test_resolve_missing_companion_raises_clear_error() -> None:
    resolver = IdentityResolver(InMemoryCompanionStore())

    with pytest.raises(IdentityNotFoundError, match="missing"):
        resolver.resolve("missing")


def test_resolve_legacy_profile_preserves_empty_references() -> None:
    profile = CompanionProfile(
        companion_id="legacy",
        name="Companion",
        personality="patient",
        speaking_style="warm",
    )
    resolver = IdentityResolver(InMemoryCompanionStore((profile,)))

    identity = resolver.resolve("legacy")

    assert identity.voice_reference is None
    assert identity.avatar_reference is None
