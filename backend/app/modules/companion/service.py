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
    ) -> CompanionProfile:
        profile = CompanionProfile(
            name=name,
            personality=personality,
            speaking_style=speaking_style,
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
    ) -> CompanionProfile:
        profile = self.get_companion(companion_id)
        updated = replace(
            profile,
            name=name,
            personality=personality,
            speaking_style=speaking_style,
            updated_at=datetime.now(UTC),
        )
        self.store.update(updated)
        return updated
