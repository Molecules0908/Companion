import asyncio
from datetime import UTC, datetime

import pytest

from app.core.companion import CompanionProfile
from app.core.contracts.memory import MemoryProvider
from app.modules.companion.identity import ResolvedIdentity
from app.modules.emotion.state import EmotionState
from app.modules.personality.context import PersonalityContextBuilder
from app.modules.proactive import (
    DefaultProactivePolicy,
    FakeDelivery,
    ProactiveConfigurationError,
    ProactiveEngine,
    ProactiveMessage,
    TriggerSignal,
    TriggerType,
)
from app.modules.proactive.context import ProactiveContext
from app.modules.proactive.context_builder import ProactiveContextBuilder
from app.modules.proactive.generator import FakeProactiveGenerator
from app.modules.relationship.models import RelationshipState


NOW = datetime(2026, 8, 7, 12, 0, tzinfo=UTC)


class FakeIdentityResolver:
    def __init__(self, identity: ResolvedIdentity) -> None:
        self.identity = identity
        self.companion_ids: list[str] = []

    def resolve(self, companion_id: str) -> ResolvedIdentity:
        self.companion_ids.append(companion_id)
        return self.identity


class RecordingMemoryProvider(MemoryProvider):
    def __init__(self, memories: list[str]) -> None:
        self.memories = memories
        self.calls: list[tuple[str, str]] = []

    async def retrieve(self, user_id: str, query: str) -> list[str]:
        self.calls.append((user_id, query))
        return self.memories


class FakeRelationshipProvider:
    def __init__(self, state: RelationshipState | None) -> None:
        self.state = state

    def get_relationship(self, user_id: str) -> RelationshipState | None:
        assert user_id == "user-1"
        return self.state


class FakeEmotionProvider:
    def __init__(self, state: EmotionState | None) -> None:
        self.state = state

    def get_emotion(self, user_id: str) -> EmotionState | None:
        assert user_id == "user-1"
        return self.state


def make_identity() -> ResolvedIdentity:
    profile = CompanionProfile(
        companion_id="momo",
        name="Momo",
        personality="warm and patient",
        speaking_style="friendly",
        behavior_rules=("Be supportive",),
    )
    personality = PersonalityContextBuilder().build(profile)
    return ResolvedIdentity(
        companion_id=profile.companion_id,
        profile=profile,
        personality=personality,
        voice_reference=None,
        avatar_reference=None,
        behavior_rules=profile.behavior_rules,
    )


def make_trigger() -> TriggerSignal:
    return TriggerSignal(
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="Check on the exam",
        metadata={"priority": 0.8},
    )


def make_builder() -> tuple[
    ProactiveContextBuilder,
    FakeIdentityResolver,
    RecordingMemoryProvider,
    RelationshipState,
    EmotionState,
]:
    identity_resolver = FakeIdentityResolver(make_identity())
    memory = RecordingMemoryProvider(["[experience] Exam tomorrow"])
    relationship = RelationshipState(
        user_id="user-1",
        familiarity=0.6,
        created_at=NOW,
        updated_at=NOW,
    )
    emotion = EmotionState(
        user_id="user-1",
        dominant_emotion="concerned",
        valence=-0.3,
        intensity=0.6,
        created_at=NOW,
        updated_at=NOW,
    )
    builder = ProactiveContextBuilder(
        companion_id="momo",
        identity_resolver=identity_resolver,
        memory=memory,
        relationship=FakeRelationshipProvider(relationship),
        emotion=FakeEmotionProvider(emotion),
    )
    return builder, identity_resolver, memory, relationship, emotion


def test_builder_creates_complete_context_from_existing_providers() -> None:
    builder, resolver, memory, relationship, emotion = make_builder()
    trigger = make_trigger()

    context = asyncio.run(builder.build(trigger))

    assert isinstance(context, ProactiveContext)
    assert context.identity is resolver.identity
    assert context.personality is context.identity.personality
    assert context.relevant_memories == ("[experience] Exam tomorrow",)
    assert context.relationship is relationship
    assert context.emotion is emotion
    assert context.trigger is trigger
    assert resolver.companion_ids == ["momo"]
    assert memory.calls == [("user-1", "Check on the exam")]


def test_builder_uses_structured_context_hint_for_retrieval() -> None:
    builder, _, memory, _, _ = make_builder()
    trigger = TriggerSignal(
        signal_id="signal-1",
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="legacy internal reason",
        reason_code="memory.follow_up_due",
        context_hint="exam follow-up",
        metadata={"priority": 0.8},
    )

    context = asyncio.run(builder.build(trigger))

    assert context.trigger.reason_code == "memory.follow_up_due"
    assert memory.calls == [("user-1", "exam follow-up")]


def test_fake_generator_uses_reason_code_not_legacy_reason() -> None:
    builder, _, _, _, _ = make_builder()
    trigger = TriggerSignal(
        signal_id="signal-1",
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="private internal reason",
        reason_code="memory.follow_up_due",
        metadata={"priority": 0.8},
    )
    context = asyncio.run(builder.build(trigger))

    message = FakeProactiveGenerator().generate(context)

    assert message == "Momo: memory.follow_up_due"


def test_fake_generator_uses_identity_and_trigger_deterministically() -> None:
    builder, _, _, _, _ = make_builder()
    context = asyncio.run(builder.build(make_trigger()))

    message = FakeProactiveGenerator().generate(context)

    assert message == "Momo: Check on the exam"


def test_existing_synchronous_handle_remains_compatible() -> None:
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
    )

    decision = engine.handle(make_trigger())

    assert decision.should_send is True
    assert delivery.messages[0].content == "Check on the exam"


def test_contextual_engine_builds_generates_and_delivers() -> None:
    builder, _, _, _, _ = make_builder()
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
        context_builder=builder,
        generator=FakeProactiveGenerator(),
    )

    decision = asyncio.run(engine.handle_contextual(make_trigger()))

    assert decision.should_send is True
    assert delivery.messages == (
        ProactiveMessage(
            user_id="user-1",
            trigger_type=TriggerType.MEMORY,
            content="Momo: Check on the exam",
        ),
    )


@pytest.mark.parametrize("missing", ["builder", "generator"])
def test_contextual_engine_requires_complete_configuration(
    missing: str,
) -> None:
    builder, _, _, _, _ = make_builder()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=FakeDelivery(),
        context_builder=None if missing == "builder" else builder,
        generator=(
            None if missing == "generator" else FakeProactiveGenerator()
        ),
    )

    with pytest.raises(ProactiveConfigurationError, match=missing):
        asyncio.run(engine.handle_contextual(make_trigger()))
