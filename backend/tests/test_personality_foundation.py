import sqlite3
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime

import pytest

from app.core.agent.context import AgentContext
from app.core.agent.state import AgentState
from app.core.agent.context_formatter import build_prompt_context
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)
from app.core.config.settings import Settings
from app.core.context.conversation_context import ConversationContext
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.runtime.builder import build_runtime
from app.core.companion import (
    CompanionProfile,
    PersonalityAvatarHint,
)
from app.modules.companion.service import CompanionService
from app.modules.companion.sqlite_store import SQLiteCompanionStore
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.profile import PersonalityProfile
from app.modules.personality.service import PersonalityService
from app.modules.personality.provider import PersonalityProvider


def test_companion_profile_expansion_has_compatible_defaults():
    traits = ["kind"]
    profile = CompanionProfile(
        name="Companion",
        personality="patient",
        speaking_style="warm",
        traits=traits,
    )
    traits.append("changed")

    assert profile.description == "温暖可靠的AI伙伴"
    assert profile.tone == "warm"
    assert profile.traits == ("kind",)
    assert profile.communication_style == "自然、简洁、有陪伴感"
    with pytest.raises(FrozenInstanceError):
        profile.tone = "cold"


def test_avatar_hint_is_an_immutable_interface_value():
    hint = PersonalityAvatarHint(emotion_bias="warm")

    assert hint.emotion_bias == "warm"
    with pytest.raises(FrozenInstanceError):
        hint.emotion_bias = "cold"


def test_sqlite_store_migrates_legacy_companion_profile(tmp_path):
    path = tmp_path / "companion.db"
    timestamp = datetime(2026, 1, 1, tzinfo=UTC).isoformat()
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
            (
                "companion-1",
                "Companion",
                "patient, friendly",
                "warm",
                timestamp,
                timestamp,
            ),
        )

    restored = SQLiteCompanionStore(path).get("companion-1")

    assert restored is not None
    assert restored.description == "patient, friendly"
    assert restored.tone == "warm"
    assert restored.traits == ("patient", "friendly")
    assert restored.communication_style == "warm"


def test_sqlite_reopen_preserves_explicit_empty_extended_fields(
    tmp_path,
):
    path = tmp_path / "companion.db"
    profile = CompanionProfile(
        name="Minimal",
        personality="legacy identity",
        speaking_style="legacy style",
        description="",
        tone="",
        traits=(),
        communication_style="",
    )
    SQLiteCompanionStore(path).save(profile)

    restored = SQLiteCompanionStore(path).get(
        profile.companion_id
    )

    assert restored == profile


def test_legacy_adapter_creates_canonical_profile():
    legacy = PersonalityProfile(
        name="Companion",
        style="warm",
        traits=["patient", "friendly"],
    )

    profile = LegacyPersonalityAdapter.to_companion_profile(legacy)

    assert isinstance(profile, CompanionProfile)
    assert profile.name == "Companion"
    assert profile.personality == "patient, friendly"
    assert profile.description == "patient, friendly"
    assert profile.tone == "warm"
    assert profile.traits == ("patient", "friendly")
    assert profile.communication_style == "warm"


def test_personality_service_reads_updates_and_builds_stable_context(
    tmp_path,
):
    companion_service = CompanionService(
        SQLiteCompanionStore(tmp_path / "companion.db")
    )
    original = companion_service.create_companion(
        "Companion",
        "温暖可靠的AI伙伴",
        "自然交流",
        description="长期陪伴用户的AI伙伴",
        tone="warm",
        traits=("friendly", "patient", "supportive"),
        communication_style="像长期陪伴用户的伙伴一样交流。",
    )
    service = PersonalityService(
        companion_service,
        original.companion_id,
    )

    assert service.get_personality() == original
    assert service.build_personality_context() == (
        "You are Companion.\n\n"
        "Name: Companion\n\n"
        "Personality: 温暖可靠的AI伙伴\n"
        "Speaking Style: 自然交流\n\n"
        "Identity:\n"
        "长期陪伴用户的AI伙伴\n\n"
        "Tone:\n"
        "warm\n\n"
        "Traits:\n"
        "- friendly\n"
        "- patient\n"
        "- supportive\n\n"
        "Communication Style:\n"
        "像长期陪伴用户的伙伴一样交流。"
    )
    assert service.get_avatar_hint() == PersonalityAvatarHint(
        emotion_bias="warm"
    )

    updated = service.update_personality(
        name="Nova",
        personality="calm",
        speaking_style="concise",
        description="A calm companion.",
        tone="calm",
        traits=("patient",),
        communication_style="Short and supportive.",
    )
    assert updated is not original
    assert updated.companion_id == original.companion_id
    assert updated.created_at == original.created_at
    assert updated.updated_at > original.updated_at
    assert service.get_personality() == updated


def test_prompt_uses_personality_context_without_memory_mutation():
    profile = CompanionProfile(
        name="Request Companion",
        personality="professional",
        speaking_style="precise",
        description="Request-only identity",
        tone="professional",
        traits=("precise",),
        communication_style="Direct.",
    )
    context = AgentContext(
        user_id="user-a",
        conversation_id="conversation-a",
        message="hello",
        memories=["name: Alice"],
        personality=profile,
        personality_context=(
            "You are Request Companion.\n\n"
            "Name: Request Companion\n\n"
            "Personality: professional\n"
            "Speaking Style: precise\n\n"
            "Identity:\nRequest-only identity"
        ),
        emotion=None,
        tools=[],
        observations=[],
    )

    prompt = build_prompt_context(context)

    assert "You are Request Companion." in prompt
    assert "Identity:\nRequest-only identity" in prompt
    assert "User Memory:\n- name: Alice" in prompt
    assert profile.name == "Request Companion"
    assert profile.traits == ("precise",)


def test_request_profile_can_build_context_without_persisting_override(
    tmp_path,
):
    companion_service = CompanionService(
        SQLiteCompanionStore(tmp_path / "companion.db")
    )
    persisted = companion_service.create_companion(
        "Companion",
        "warm",
        "friendly",
        tone="warm",
    )
    service = PersonalityService(
        companion_service,
        persisted.companion_id,
    )
    override = replace(
        persisted,
        name="Professional Companion",
        tone="professional",
    )

    text = service.build_personality_context(override)

    assert "You are Professional Companion." in text
    assert "professional" in text
    assert service.get_personality() == persisted


class EmptyMemory(MemoryProvider):
    async def retrieve(self, user_id: str, query: str) -> list[str]:
        return []

    async def retrieve_all(self, user_id: str) -> list[str]:
        return []


class RecordingLLM:
    def __init__(self) -> None:
        self.prompt = ""

    async def generate(self, prompt: str) -> str:
        self.prompt = prompt
        return "reply"


class NullOutput(OutputAdapter):
    async def send(self, content: str) -> None:
        return None


@pytest.mark.anyio
async def test_orchestrator_request_personality_has_priority(
    tmp_path,
):
    companion_service = CompanionService(
        SQLiteCompanionStore(tmp_path / "companion.db")
    )
    persisted = companion_service.create_companion(
        "Persisted Companion",
        "warm",
        "friendly",
        description="Persisted identity",
        tone="warm",
        traits=("friendly",),
        communication_style="Caring.",
    )
    service = PersonalityService(
        companion_service,
        persisted.companion_id,
    )
    llm = RecordingLLM()
    orchestrator = ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=llm,
        output=NullOutput(),
        personality=PersonalityProvider(service),
    )
    override = replace(
        persisted,
        name="Request Companion",
        description="Request identity",
        tone="professional",
    )
    token = bind_companion_execution_context(
        CompanionExecutionContext(profile=override)
    )
    try:
        await orchestrator.reason(
            AgentState(
                user_id="user-a",
                conversation_id="conversation-a",
                user_message="hello",
            )
        )
    finally:
        reset_companion_execution_context(token)

    assert "You are Request Companion." in llm.prompt
    assert "Request identity" in llm.prompt
    assert "Tone:\nprofessional" in llm.prompt
    assert service.get_personality() == persisted


@pytest.mark.anyio
async def test_handle_request_personality_has_priority(
    tmp_path,
):
    companion_service = CompanionService(
        SQLiteCompanionStore(tmp_path / "companion.db")
    )
    persisted = companion_service.create_companion(
        "Persisted Companion",
        "warm",
        "friendly",
        description="Persisted identity",
        tone="warm",
    )
    service = PersonalityService(
        companion_service,
        persisted.companion_id,
    )
    llm = RecordingLLM()
    orchestrator = ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=llm,
        output=NullOutput(),
        personality=PersonalityProvider(service),
    )
    override = replace(
        persisted,
        name="Request Companion",
        description="Request identity",
        tone="professional",
    )
    token = bind_companion_execution_context(
        CompanionExecutionContext(profile=override)
    )
    try:
        await orchestrator.handle(
            ConversationContext(
                user_id="user-a",
                message="hello",
            )
        )
    finally:
        reset_companion_execution_context(token)

    assert "You are Request Companion." in llm.prompt
    assert "Tone:\nprofessional" in llm.prompt
    assert service.get_personality() == persisted


def test_runtime_reuses_single_persisted_default_personality(
    tmp_path,
):
    settings = Settings(
        task_database_path=str(tmp_path / "task.db"),
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(
            tmp_path / "conversation.db"
        ),
        companion_database_path=str(tmp_path / "companion.db"),
    )

    first = build_runtime(settings=settings)
    second = build_runtime(settings=settings)
    first_profile = (
        first.orchestrator.personality.get_profile()
    )
    second_profile = (
        second.orchestrator.personality.get_profile()
    )

    assert first_profile == second_profile
    assert first_profile.name == "Companion"
    assert first_profile.personality == "patient, friendly"
    assert first_profile.description == "温暖可靠的AI伙伴"
    assert first_profile.tone == "warm"
    assert first_profile.traits == (
        "friendly",
        "patient",
        "supportive",
    )


def test_chat_builder_routes_profile_reads_through_personality_service(
    tmp_path,
):
    from app.core.runtime.builder import build_chat_service

    runtime = build_runtime(
        settings=Settings(
            task_database_path=str(tmp_path / "task.db"),
            memory_database_path=str(tmp_path / "memory.db"),
            conversation_database_path=str(
                tmp_path / "conversation.db"
            ),
            companion_database_path=str(
                tmp_path / "companion.db"
            ),
        )
    )
    chat_service = build_chat_service(
        runtime.agent_controller,
        tmp_path / "conversation.db",
        tmp_path / "companion.db",
    )

    assert isinstance(
        chat_service.personality_service,
        PersonalityService,
    )
    assert (
        chat_service.personality_service.get_personality()
        == chat_service.companion_service.get_companion(
            chat_service.companion_id
        )
    )
