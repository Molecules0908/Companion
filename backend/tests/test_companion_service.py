from datetime import UTC, datetime

import pytest

from app.core.companion import CompanionProfile
from app.modules.companion.service import CompanionService


class FakeCompanionStore:
    def __init__(self) -> None:
        self.items: dict[str, CompanionProfile] = {}
        self.updated: list[CompanionProfile] = []

    def save(self, profile: CompanionProfile) -> None:
        self.items[profile.companion_id] = profile

    def get(
        self,
        companion_id: str,
    ) -> CompanionProfile | None:
        return self.items.get(companion_id)

    def get_default(self) -> CompanionProfile | None:
        return next(iter(self.items.values()), None)

    def update(self, profile: CompanionProfile) -> None:
        if profile.companion_id not in self.items:
            raise KeyError(profile.companion_id)
        self.items[profile.companion_id] = profile
        self.updated.append(profile)


def test_service_creates_and_gets_companion():
    store = FakeCompanionStore()
    service = CompanionService(store)

    profile = service.create_companion(
        "Companion",
        "patient, friendly",
        "warm",
    )

    assert store.items[profile.companion_id] is profile
    assert service.get_companion(profile.companion_id) is profile


def test_service_updates_immutable_profile_snapshot():
    store = FakeCompanionStore()
    service = CompanionService(store)
    original = CompanionProfile(
        name="Companion",
        personality="patient",
        speaking_style="warm",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    store.save(original)

    updated = service.update_profile(
        original.companion_id,
        "Nova",
        "patient, curious",
        "concise",
    )

    assert updated is not original
    assert updated.companion_id == original.companion_id
    assert updated.created_at == original.created_at
    assert updated.updated_at > original.updated_at
    assert updated.name == "Nova"
    assert updated.personality == "patient, curious"
    assert updated.speaking_style == "concise"
    assert updated.style.tone == "concise"
    assert store.updated == [updated]


def test_service_missing_profile_raises_key_error():
    service = CompanionService(FakeCompanionStore())

    with pytest.raises(KeyError, match="missing"):
        service.get_companion("missing")
    with pytest.raises(KeyError, match="missing"):
        service.update_profile(
            "missing",
            "name",
            "personality",
            "style",
        )
