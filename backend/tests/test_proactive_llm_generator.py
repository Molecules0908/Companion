import asyncio
from datetime import UTC, datetime

import pytest

from app.core.companion import CompanionProfile, PersonalityTraits
from app.core.llm.models import LLMResponse
from app.modules.companion.identity import ResolvedIdentity
from app.modules.emotion.state import EmotionState
from app.modules.personality.context import PersonalityContextBuilder
from app.modules.proactive import (
    DefaultProactivePolicy,
    FakeDelivery,
    FakeProactiveGenerator,
    ProactiveEngine,
    ProactiveMessage,
    TriggerSignal,
    TriggerType,
)
from app.modules.proactive.context import ProactiveContext
from app.modules.proactive.generator import AsyncProactiveMessageGenerator
from app.modules.proactive.llm_generator import LLMProactiveGenerator
from app.modules.relationship.models import RelationshipState


NOW = datetime(2026, 8, 7, 12, 0, tzinfo=UTC)


class RecordingAsyncLLM:
    def __init__(self, content: str = "记得照顾好自己，考试加油。") -> None:
        self.content = content
        self.prompts: list[str] = []

    async def generate(self, prompt: str) -> LLMResponse:
        self.prompts.append(prompt)
        return LLMResponse(
            content=self.content,
            provider="fake",
            model="fake-model",
        )


class FailingAsyncLLM:
    async def generate(self, prompt: str) -> LLMResponse:
        raise RuntimeError("llm unavailable")


class StaticContextBuilder:
    def __init__(self, context: ProactiveContext) -> None:
        self.context = context

    async def build(self, trigger: TriggerSignal) -> ProactiveContext:
        assert trigger is self.context.trigger
        return self.context


def make_context() -> ProactiveContext:
    profile = CompanionProfile(
        companion_id="momo",
        name="Momo",
        identity="温暖的 AI 陪伴伙伴",
        personality="温暖、耐心并且喜欢鼓励用户",
        speaking_style="friendly",
        traits=PersonalityTraits(warmth=0.9, patience=0.9),
    )
    personality = PersonalityContextBuilder().build(profile)
    identity = ResolvedIdentity(
        companion_id=profile.companion_id,
        profile=profile,
        personality=personality,
        voice_reference=None,
        avatar_reference=None,
        behavior_rules=profile.behavior_rules,
    )
    trigger = TriggerSignal(
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="Follow up on: The user has an exam tomorrow",
        metadata={"priority": 0.8},
    )
    return ProactiveContext(
        identity=identity,
        personality=identity.personality,
        relevant_memories=("[experience] The user has an exam tomorrow",),
        relationship=RelationshipState(
            user_id="user-1",
            familiarity=0.6,
            trust=0.7,
            affection=0.5,
            interaction_count=12,
            created_at=NOW,
            updated_at=NOW,
        ),
        emotion=EmotionState(
            user_id="user-1",
            dominant_emotion="concerned",
            valence=-0.3,
            arousal=0.4,
            intensity=0.6,
            created_at=NOW,
            updated_at=NOW,
        ),
        trigger=trigger,
    )


def test_llm_generator_builds_complete_deterministic_prompt() -> None:
    llm = RecordingAsyncLLM()
    generator = LLMProactiveGenerator(llm)

    result = asyncio.run(generator.generate(make_context()))

    assert result == "记得照顾好自己，考试加油。"
    assert len(llm.prompts) == 1
    prompt = llm.prompts[0]
    assert "你是 Momo，一个 AI 陪伴伙伴。" in prompt
    assert "温暖的 AI 陪伴伙伴" in prompt
    assert "温暖、耐心并且喜欢鼓励用户" in prompt
    assert "Follow up on: The user has an exam tomorrow" in prompt
    assert "[experience] The user has an exam tomorrow" in prompt
    assert "familiarity=0.6" in prompt
    assert "dominant_emotion=concerned" in prompt
    assert "warmth=0.9" in prompt
    assert "\r" not in prompt
    assert prompt == prompt.strip("\n")


def test_llm_generator_implements_async_generator_protocol() -> None:
    generator = LLMProactiveGenerator(RecordingAsyncLLM())

    assert isinstance(generator, AsyncProactiveMessageGenerator)


def test_llm_generator_propagates_provider_error() -> None:
    generator = LLMProactiveGenerator(FailingAsyncLLM())

    with pytest.raises(RuntimeError, match="llm unavailable"):
        asyncio.run(generator.generate(make_context()))


def test_contextual_engine_still_accepts_synchronous_generator() -> None:
    context = make_context()
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
        context_builder=StaticContextBuilder(context),
        generator=FakeProactiveGenerator(),
    )

    asyncio.run(engine.handle_contextual(context.trigger))

    assert delivery.messages[0].content == (
        "Momo: Follow up on: The user has an exam tomorrow"
    )


def test_contextual_engine_awaits_llm_generator() -> None:
    context = make_context()
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
        context_builder=StaticContextBuilder(context),
        generator=LLMProactiveGenerator(RecordingAsyncLLM("自然回复")),
    )

    decision = asyncio.run(engine.handle_contextual(context.trigger))

    assert decision.should_send is True
    assert delivery.messages == (
        ProactiveMessage(
            user_id="user-1",
            trigger_type=TriggerType.MEMORY,
            content="自然回复",
        ),
    )


def test_llm_failure_does_not_deliver() -> None:
    context = make_context()
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
        context_builder=StaticContextBuilder(context),
        generator=LLMProactiveGenerator(FailingAsyncLLM()),
    )

    with pytest.raises(RuntimeError, match="llm unavailable"):
        asyncio.run(engine.handle_contextual(context.trigger))

    assert delivery.messages == ()
