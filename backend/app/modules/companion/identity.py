from dataclasses import dataclass

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    VoiceReference,
)
from app.modules.companion.store import CompanionStore
from app.modules.personality.context import (
    PersonalityContext,
    PersonalityContextBuilder,
)


class IdentityNotFoundError(LookupError):
    """Raised when a Companion identity cannot be resolved."""


@dataclass(frozen=True, kw_only=True, slots=True)
class ResolvedIdentity:
    """Request-safe identity view derived from one CompanionProfile."""

    companion_id: str
    profile: CompanionProfile
    personality: PersonalityContext
    voice_reference: VoiceReference | None
    avatar_reference: AvatarReference | None
    behavior_rules: tuple[str, ...]


class IdentityResolver:
    """Resolve a persisted CompanionProfile into its runtime identity view."""

    def __init__(
        self,
        store: CompanionStore,
        personality_builder: PersonalityContextBuilder = PersonalityContextBuilder(),
    ) -> None:
        self.store = store
        self.personality_builder = personality_builder

    def resolve(self, companion_id: str) -> ResolvedIdentity:
        profile = self.store.get(companion_id)
        if profile is None:
            raise IdentityNotFoundError(
                f"Companion identity not found: {companion_id}"
            )
        return ResolvedIdentity(
            companion_id=profile.companion_id,
            profile=profile,
            personality=self.personality_builder.build(profile),
            voice_reference=profile.voice_reference,
            avatar_reference=profile.avatar_reference,
            behavior_rules=profile.behavior_rules,
        )
