from datetime import UTC, datetime, timedelta

from app.memory.models import Memory
from app.memory.types import MemoryType
from app.modules.emotion.state import EmotionState
from app.modules.proactive import TriggerType
from app.modules.proactive.sources import (
    EmotionTriggerSource,
    MemoryTriggerSource,
    RelationshipTriggerSource,
)
from app.modules.relationship.models import RelationshipState


NOW = datetime(2026, 8, 7, 12, 0, tzinfo=UTC)


def make_memory(
    *,
    memory_type: MemoryType = MemoryType.EXPERIENCE,
    importance: float = 0.7,
) -> Memory:
    return Memory(
        type=memory_type,
        content="The user has an exam tomorrow",
        importance=importance,
        created_at=NOW,
        updated_at=NOW,
    )


def make_emotion(*, valence: float, intensity: float) -> EmotionState:
    return EmotionState(
        user_id="user-1",
        dominant_emotion="sad",
        valence=valence,
        intensity=intensity,
        created_at=NOW,
        updated_at=NOW,
    )


def make_relationship(
    last_interaction_time: datetime | None,
) -> RelationshipState:
    return RelationshipState(
        user_id="user-1",
        last_interaction_time=last_interaction_time,
        created_at=NOW - timedelta(days=60),
        updated_at=NOW - timedelta(days=1),
    )


def test_memory_source_creates_trigger_for_important_experience() -> None:
    trigger = MemoryTriggerSource().create(
        "user-1",
        make_memory(importance=0.7),
    )

    assert trigger is not None
    assert trigger.user_id == "user-1"
    assert trigger.trigger_type is TriggerType.MEMORY
    assert trigger.reason == (
        "Follow up on: The user has an exam tomorrow"
    )
    assert trigger.metadata == {"priority": 0.7}


def test_memory_source_ignores_low_importance_experience() -> None:
    trigger = MemoryTriggerSource().create(
        "user-1",
        make_memory(importance=0.69),
    )

    assert trigger is None


def test_memory_source_ignores_non_experience_memory() -> None:
    trigger = MemoryTriggerSource().create(
        "user-1",
        make_memory(
            memory_type=MemoryType.PREFERENCE,
            importance=0.9,
        ),
    )

    assert trigger is None


def test_emotion_source_creates_trigger_for_high_negative_state() -> None:
    trigger = EmotionTriggerSource().create(
        make_emotion(valence=-0.8, intensity=0.9)
    )

    assert trigger is not None
    assert trigger.user_id == "user-1"
    assert trigger.trigger_type is TriggerType.EMOTION
    assert trigger.reason == "I wanted to check in with you."
    assert trigger.metadata == {"priority": 0.9}


def test_emotion_source_ignores_insufficiently_negative_state() -> None:
    trigger = EmotionTriggerSource().create(
        make_emotion(valence=-0.4, intensity=0.9)
    )

    assert trigger is None


def test_emotion_source_ignores_low_intensity_state() -> None:
    trigger = EmotionTriggerSource().create(
        make_emotion(valence=-0.8, intensity=0.6)
    )

    assert trigger is None


def test_relationship_source_creates_trigger_after_thirty_days() -> None:
    trigger = RelationshipTriggerSource().create(
        make_relationship(NOW - timedelta(days=30)),
        NOW,
    )

    assert trigger is not None
    assert trigger.user_id == "user-1"
    assert trigger.trigger_type is TriggerType.RELATIONSHIP
    assert trigger.reason == "It has been a while. How have you been?"
    assert trigger.metadata == {"priority": 0.7}


def test_relationship_source_ignores_twenty_nine_days() -> None:
    trigger = RelationshipTriggerSource().create(
        make_relationship(NOW - timedelta(days=29)),
        NOW,
    )

    assert trigger is None


def test_relationship_source_ignores_missing_interaction_time() -> None:
    trigger = RelationshipTriggerSource().create(
        make_relationship(None),
        NOW,
    )

    assert trigger is None
