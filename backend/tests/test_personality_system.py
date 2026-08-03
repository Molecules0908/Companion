from dataclasses import FrozenInstanceError

import pytest

from app.core.companion import CompanionProfile, PersonalityTraits, SpeakingStyle
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.context import (
    PersonalityContext,
    PersonalityContextBuilder,
)
from app.modules.personality.profile import PersonalityProfile
from app.modules.personality.provider import PersonalityProvider
from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.config.settings import Settings
from app.core.runtime.builder import build_runtime
from app.modules.companion.service import CompanionService


def test_legacy_profile_adapts_to_companion_profile() -> None:
    legacy = PersonalityProfile(
        name="Companion",
        style="warm",
        traits=["patient", "friendly"],
    )

    profile = LegacyPersonalityAdapter().to_companion_profile(legacy)

    assert profile.name == "Companion"
    assert profile.personality == "patient, friendly"
    assert profile.speaking_style == "warm"
    assert profile.style.tone == "warm"


def test_provider_reads_the_single_companion_profile_for_any_user() -> None:
    profile = CompanionProfile(
        name="Companion",
        personality="patient",
        speaking_style="warm",
    )

    class Service:
        def get_default_profile(self):
            return profile

    provider = PersonalityProvider(Service())

    assert provider.get_personality("user-a") is profile
    assert provider.get_personality("user-b") is profile
    assert provider.get_profile() is profile


def test_provider_persists_a_default_profile_when_store_is_empty() -> None:
    class Service:
        def __init__(self):
            self.created = None

        def get_default_profile(self):
            return None

        def create_companion(self, name, personality, speaking_style):
            self.created = CompanionProfile(
                name=name,
                personality=personality,
                speaking_style=speaking_style,
            )
            return self.created

    service = Service()
    profile = PersonalityProvider(service).get_personality("user-a")

    assert profile is service.created
    assert profile is not None
    assert profile.name == "Companion"
    assert profile.traits == PersonalityTraits()


def test_provider_does_not_fabricate_an_unpersisted_profile() -> None:
    class ReadOnlyEmptyService:
        def get_default_profile(self):
            return None

    assert (
        PersonalityProvider(ReadOnlyEmptyService()).get_personality("user-a")
        is None
    )


def test_context_builder_returns_immutable_structured_context() -> None:
    profile = CompanionProfile(
        name="Companion",
        personality="warm and reliable",
        speaking_style="friendly",
        identity="Long-term AI companion",
        traits=PersonalityTraits(warmth=0.9),
        style=SpeakingStyle(tone="caring"),
        behavior_rules=("Be honest",),
        preferences=("Prefer concise language",),
    )

    context = PersonalityContextBuilder().build(profile)

    assert context == PersonalityContext(
        name="Companion",
        identity="Long-term AI companion",
        description="warm and reliable",
        traits=profile.traits,
        speaking_style=profile.style,
        behavior_rules=("Be honest",),
        preferences=("Prefer concise language",),
    )
    with pytest.raises(FrozenInstanceError):
        context.identity = "changed"


class RecordingMemory:
    def __init__(self, events):
        self.events = events

    async def retrieve(self, user_id, query):
        self.events.append("memory")
        return ["[preference] user likes concise replies"]

    async def retrieve_all(self, user_id):
        self.events.append("memory")
        return []


class RecordingOutput:
    async def send(self, message):
        return None


class RecordingLLM:
    def __init__(self, events):
        self.events = events
        self.prompt = ""

    async def generate(self, prompt):
        self.events.append("llm")
        self.prompt = prompt
        return "reply"


@pytest.mark.anyio
async def test_orchestrator_retrieves_memory_then_personality_context() -> None:
    events = []
    profile = CompanionProfile(
        name="Companion",
        personality="warm and reliable",
        speaking_style="friendly",
        identity="Long-term AI companion",
        behavior_rules=("Be honest",),
    )

    class Provider:
        def get_personality(self, user_id):
            events.append("personality")
            return profile

    llm = RecordingLLM(events)
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        personality=Provider(),
        llm=llm,
        output=RecordingOutput(),
    )

    assert await orchestrator.handle(
        ConversationContext(user_id="user-a", message="hello")
    ) == "reply"
    assert events == ["memory", "personality", "llm"]
    assert "Identity:\nLong-term AI companion" in llm.prompt
    assert "Warmth: 0.8" in llm.prompt
    assert "Behavior Rules:\n- Be honest" in llm.prompt
    assert "[preference] user likes concise replies" in llm.prompt


@pytest.mark.anyio
async def test_personality_failure_is_fail_open_without_losing_memory() -> None:
    events = []

    class BrokenProvider:
        def get_personality(self, user_id):
            events.append("personality")
            raise RuntimeError("profile unavailable")

    llm = RecordingLLM(events)
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        personality=BrokenProvider(),
        llm=llm,
        output=RecordingOutput(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="user-a", message="hello")
    )

    assert result == "reply"
    assert events == ["memory", "personality", "llm"]
    assert "[preference] user likes concise replies" in llm.prompt


def test_runtime_uses_persisted_companion_profile_as_single_source(tmp_path) -> None:
    settings = Settings(
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(tmp_path / "conversation.db"),
        companion_database_path=str(tmp_path / "companion.db"),
        task_database_path=str(tmp_path / "task.db"),
        vision_database_path=str(tmp_path / "vision.db"),
    )

    runtime = build_runtime(settings)

    provider = runtime.orchestrator.personality
    assert isinstance(provider.service, CompanionService)
    assert provider.get_personality("user-a") is not None
