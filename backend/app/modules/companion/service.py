from dataclasses import replace
from datetime import UTC, datetime

from app.core.companion import CompanionProfile
from app.modules.companion.store import CompanionStore


class CompanionService:
    """Business operations for the stable Companion profile."""

    def __init__(self, store: CompanionStore) -> None:
        self.store = store

    def create_companion(
        self,
        name: str,
        personality: str,
        speaking_style: str,
        *,
        description: str = "温暖可靠的AI伙伴",
        tone: str = "warm",
        traits: tuple[str, ...] = (
            "friendly",
            "patient",
            "supportive",
        ),
        communication_style: str = "自然、简洁、有陪伴感",
    ) -> CompanionProfile:
        profile = CompanionProfile(
            name=name,
            personality=personality,
            speaking_style=speaking_style,
            description=description,
            tone=tone,
            traits=traits,
            communication_style=communication_style,
        )
        self.store.save(profile)
        return profile

    def get_companion(
        self,
        companion_id: str,
    ) -> CompanionProfile:
        profile = self.store.get(companion_id)
        if profile is None:
            raise KeyError(companion_id)
        return profile

    def update_profile(
        self,
        companion_id: str,
        name: str,
        personality: str,
        speaking_style: str,
        *,
        description: str | None = None,
        tone: str | None = None,
        traits: tuple[str, ...] | None = None,
        communication_style: str | None = None,
    ) -> CompanionProfile:
        profile = self.get_companion(companion_id)
        updated = replace(
            profile,
            name=name,
            personality=personality,
            speaking_style=speaking_style,
            description=(
                profile.description
                if description is None
                else description
            ),
            tone=profile.tone if tone is None else tone,
            traits=profile.traits if traits is None else traits,
            communication_style=(
                profile.communication_style
                if communication_style is None
                else communication_style
            ),
            updated_at=datetime.now(UTC),
        )
        self.store.update(updated)
        return updated
