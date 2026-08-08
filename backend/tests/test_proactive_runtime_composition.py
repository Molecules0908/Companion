from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.core.config.settings import Settings
from app.core.runtime.builder import build_runtime
from app.modules.proactive import FakeDelivery, TriggerSignal, TriggerType
from app.modules.proactive.generator import FakeProactiveGenerator
from app.modules.proactive.runtime import ProactiveExecutionStatus
from app.modules.proactive.state import (
    DeliveryStatus,
    InMemoryProactiveDeliveryRepository,
    InMemoryProactivePreferenceRepository,
    InMemoryProactiveRuntimeStateRepository,
    ProactivePreference,
    RuntimeScopeType,
)


NOW = datetime(2026, 8, 8, 9, 0, tzinfo=UTC)


def make_settings(tmp_path: Path, *, proactive_enabled: bool) -> Settings:
    return Settings(
        proactive_enabled=proactive_enabled,
        task_database_path=str(tmp_path / "task.db"),
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(tmp_path / "conversation.db"),
        companion_database_path=str(tmp_path / "companion.db"),
        relationship_database_path=str(tmp_path / "relationship.db"),
        emotion_database_path=str(tmp_path / "emotion.db"),
        avatar_database_path=str(tmp_path / "avatar.db"),
        voice_database_path=str(tmp_path / "voice.db"),
        vision_database_path=str(tmp_path / "vision.db"),
    )


def make_trigger(signal_id: str = "signal-1") -> TriggerSignal:
    return TriggerSignal(
        signal_id=signal_id,
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="Follow up",
        reason_code="memory.follow_up_due",
        metadata={"priority": 0.8},
    )


@pytest.mark.anyio
async def test_production_builder_composes_state_aware_proactive_runtime(
    tmp_path: Path,
) -> None:
    preferences = InMemoryProactivePreferenceRepository()
    states = InMemoryProactiveRuntimeStateRepository()
    records = InMemoryProactiveDeliveryRepository()
    delivery = FakeDelivery()
    runtime = build_runtime(
        settings=make_settings(tmp_path, proactive_enabled=True),
        proactive_delivery=delivery,
        proactive_generator=FakeProactiveGenerator(),
        proactive_preference_repository=preferences,
        proactive_runtime_state_repository=states,
        proactive_delivery_repository=records,
        proactive_clock=lambda: NOW,
        proactive_id_factory=iter(("delivery-1", "lease-1")).__next__,
    )
    preferences.save(
        ProactivePreference(
            user_id="user-1",
            enabled=True,
            timezone="UTC",
            allowed_trigger_types={"memory"},
            allowed_channels={"desktop"},
            minimum_cooldown=timedelta(minutes=5),
            daily_budget=3,
        )
    )

    result = await runtime.submit_proactive(make_trigger())

    assert runtime.proactive_runtime is not None
    assert result.status is ProactiveExecutionStatus.DELIVERED
    assert delivery.messages[0].content.startswith("Companion:")
    assert records.get("delivery-1").status is DeliveryStatus.DELIVERED  # type: ignore[union-attr]
    state = states.get("user-1", RuntimeScopeType.USER, "user-1")
    assert state is not None
    assert state.delivered_count == 1


@pytest.mark.anyio
async def test_default_composition_keeps_proactive_disabled(
    tmp_path: Path,
) -> None:
    runtime = build_runtime(
        settings=make_settings(tmp_path, proactive_enabled=False),
    )

    result = await runtime.submit_proactive(make_trigger())

    assert runtime.proactive_runtime is None
    assert result.status is ProactiveExecutionStatus.SUPPRESSED
    assert result.reason == "runtime_not_configured"


def test_enabled_composition_requires_explicit_delivery_port(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="delivery"):
        build_runtime(
            settings=make_settings(tmp_path, proactive_enabled=True),
        )


def test_enabled_composition_requires_explicit_state_repositories(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="repositories"):
        build_runtime(
            settings=make_settings(tmp_path, proactive_enabled=True),
            proactive_delivery=FakeDelivery(),
            proactive_generator=FakeProactiveGenerator(),
        )


@pytest.mark.anyio
async def test_reactive_chat_is_unchanged_when_proactive_is_enabled(
    tmp_path: Path,
) -> None:
    runtime = build_runtime(
        settings=make_settings(tmp_path, proactive_enabled=True),
        proactive_delivery=FakeDelivery(),
        proactive_generator=FakeProactiveGenerator(),
        proactive_preference_repository=InMemoryProactivePreferenceRepository(),
        proactive_runtime_state_repository=(
            InMemoryProactiveRuntimeStateRepository()
        ),
        proactive_delivery_repository=InMemoryProactiveDeliveryRepository(),
    )

    result = await runtime.chat("user-1", "hello")

    assert result == "mock response"
