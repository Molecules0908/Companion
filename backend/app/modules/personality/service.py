from app.core.companion import (
    CompanionProfile,
    PersonalityAvatarHint,
)
from app.modules.companion.service import CompanionService
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.profile import PersonalityProfile


class PersonalityService:
    """Canonical Companion personality business facade."""

    def __init__(
        self,
        companion_service: CompanionService | PersonalityProfile,
        companion_id: str | None = None,
    ) -> None:
        self._companion_service: CompanionService | None
        self._companion_id: str
        self._compatibility_profile: CompanionProfile | None
        if isinstance(companion_service, PersonalityProfile):
            profile = (
                LegacyPersonalityAdapter.to_companion_profile(
                    companion_service
                )
            )
            self._companion_service = None
            self._companion_id = profile.companion_id
            self._compatibility_profile = profile
            return
        if companion_id is None:
            raise TypeError(
                "companion_id is required with CompanionService"
            )
        self._companion_service = companion_service
        self._companion_id = companion_id
        self._compatibility_profile = None

    def get_personality(self) -> CompanionProfile:
        if self._companion_service is None:
            assert self._compatibility_profile is not None
            return self._compatibility_profile
        return self._companion_service.get_companion(
            self._companion_id
        )

    def get_profile(self) -> CompanionProfile:
        """Compatibility alias for the historical provider contract."""

        return self.get_personality()

    def update_personality(
        self,
        *,
        name: str,
        personality: str,
        speaking_style: str,
        description: str,
        tone: str,
        traits: tuple[str, ...],
        communication_style: str,
    ) -> CompanionProfile:
        if self._companion_service is None:
            raise RuntimeError(
                "Persistent personality service is not configured"
            )
        return self._companion_service.update_profile(
            self._companion_id,
            name,
            personality,
            speaking_style,
            description=description,
            tone=tone,
            traits=traits,
            communication_style=communication_style,
        )

    def update_profile(
        self,
        profile: PersonalityProfile,
    ) -> None:
        """Compatibility update for legacy in-memory callers."""

        if self._companion_service is not None:
            canonical = (
                LegacyPersonalityAdapter.to_companion_profile(
                    profile
                )
            )
            self.update_personality(
                name=canonical.name,
                personality=canonical.personality,
                speaking_style=canonical.speaking_style,
                description=canonical.description,
                tone=canonical.tone,
                traits=canonical.traits,
                communication_style=(
                    canonical.communication_style
                ),
            )
            return
        self._compatibility_profile = (
            LegacyPersonalityAdapter.to_companion_profile(profile)
        )
        self._companion_id = (
            self._compatibility_profile.companion_id
        )

    def build_personality_context(
        self,
        profile: CompanionProfile | None = None,
    ) -> str:
        selected = profile or self.get_personality()
        traits = "\n".join(
            f"- {trait}" for trait in selected.traits
        )
        return (
            f"You are {selected.name}.\n\n"
            f"Name: {selected.name}\n\n"
            f"Personality: {selected.personality}\n"
            f"Speaking Style: {selected.speaking_style}\n\n"
            f"Identity:\n{selected.description}\n\n"
            f"Tone:\n{selected.tone}\n\n"
            f"Traits:\n{traits}\n\n"
            "Communication Style:\n"
            f"{selected.communication_style}"
        )

    def get_avatar_hint(self) -> PersonalityAvatarHint:
        return PersonalityAvatarHint(
            emotion_bias=self.get_personality().tone
        )
