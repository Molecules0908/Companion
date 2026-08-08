from dataclasses import replace
from datetime import UTC, datetime, timedelta
import sqlite3

import pytest

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    VoiceReference,
)
from app.core.companion.personality import PersonalityTraits, SpeakingStyle
from app.modules.companion.sqlite_store import (
    SQLiteCompanionStore,
)


def make_profile(
    companion_id: str,
    created_at: datetime,
) -> CompanionProfile:
    return CompanionProfile(
        companion_id=companion_id,
        name=companion_id,
        personality="patient",
        speaking_style="warm",
        created_at=created_at,
        updated_at=created_at,
    )


def test_sqlite_companion_store_recovers_and_updates(tmp_path):
    path = tmp_path / "companion.db"
    profile = make_profile(
        "companion-1",
        datetime.now(UTC),
    )
    first = SQLiteCompanionStore(path)
    first.save(profile)
    updated = replace(
        profile,
        speaking_style="concise",
        updated_at=profile.updated_at + timedelta(seconds=1),
    )
    first.update(updated)

    restored = SQLiteCompanionStore(path).get(
        profile.companion_id
    )

    assert restored == updated
    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.updated_at.tzinfo is UTC
    assert first.get("missing") is None
    with pytest.raises(KeyError, match="missing"):
        first.update(
            replace(updated, companion_id="missing")
        )


def test_get_default_uses_stable_oldest_order(tmp_path):
    store = SQLiteCompanionStore(
        tmp_path / "companion.db"
    )
    now = datetime.now(UTC)
    newer = make_profile("companion-z", now)
    same_b = make_profile(
        "companion-b",
        now - timedelta(minutes=1),
    )
    same_a = make_profile(
        "companion-a",
        now - timedelta(minutes=1),
    )
    for profile in (newer, same_b, same_a):
        store.save(profile)

    assert store.get_default() == same_a


def test_get_default_returns_none_for_empty_store(tmp_path):
    store = SQLiteCompanionStore(
        tmp_path / "companion.db"
    )

    assert store.get_default() is None


def test_sqlite_store_round_trips_v079_personality_fields(tmp_path):
    store = SQLiteCompanionStore(tmp_path / "companion.db")
    profile = CompanionProfile(
        name="Companion",
        personality="warm companion",
        speaking_style="friendly",
        identity="A reliable long-term companion",
        traits=PersonalityTraits(warmth=0.9, humor=0.6),
        style=SpeakingStyle(
            tone="caring",
            response_length="short",
            emoji_usage="none",
            formality=0.2,
        ),
        behavior_rules=("Be honest",),
        preferences=("Use concise replies",),
    )

    store.save(profile)

    assert SQLiteCompanionStore(store.database_path).get(profile.companion_id) == profile


def test_sqlite_store_round_trips_identity_references(tmp_path) -> None:
    store = SQLiteCompanionStore(tmp_path / "companion.db")
    profile = CompanionProfile(
        name="Momo",
        personality="warm",
        speaking_style="friendly",
        voice_reference=VoiceReference(
            voice_id="test_voice",
            provider="cosyvoice",
        ),
        avatar_reference=AvatarReference(avatar_id="momo"),
    )

    store.save(profile)

    assert SQLiteCompanionStore(store.database_path).get(profile.companion_id) == profile


def test_sqlite_store_migrates_old_profile_with_defaults(tmp_path):
    path = tmp_path / "legacy-companion.db"
    now = datetime.now(UTC).isoformat()
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE companion_profiles (
                companion_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                personality TEXT NOT NULL,
                speaking_style TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO companion_profiles VALUES (?, ?, ?, ?, ?, ?)",
            ("legacy", "Companion", "patient", "warm", now, now),
        )

    restored = SQLiteCompanionStore(path).get("legacy")

    assert restored is not None
    assert restored.identity == "温暖可靠的 AI 伙伴"
    assert restored.traits == PersonalityTraits()
    assert restored.style == SpeakingStyle(tone="warm")
    assert restored.voice_reference is None
    assert restored.avatar_reference is None
    with sqlite3.connect(path) as connection:
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(companion_profiles)")
        }
    assert {"voice_reference_json", "avatar_reference_json"} <= columns
