from datetime import UTC, datetime, timedelta

import pytest

from app.modules.proactive import (
    DefaultProactivePolicy,
    FakeDelivery,
    ProactiveEngine,
    TriggerSignal,
    TriggerType,
)
from app.modules.proactive.runtime import (
    ProactiveExecutionStatus,
    ProactiveRuntime,
)
from app.modules.proactive.state import (
    DeliveryStatus,
    InMemoryProactiveDeliveryRepository,
    InMemoryProactivePreferenceRepository,
    InMemoryProactiveRuntimeStateRepository,
    ProactivePreference,
    ProactiveStateService,
    RuntimeScopeType,
)


NOW = datetime(2026, 8, 8, 9, 0, tzinfo=UTC)


class StaticContextBuilder:
    async def build(self, trigger: TriggerSignal) -> object:
        return object()


class ConstantGenerator:
    def generate(self, context: object) -> str:
        return "A gentle check-in"


class FailingGenerator:
    def generate(self, context: object) -> str:
        raise RuntimeError("generation failed")


class FailingPreferenceRepository:
    def get(self, user_id: str) -> None:
        raise RuntimeError("preference store unavailable")


class FailOnceAfterClaimRuntimeStateRepository(
    InMemoryProactiveRuntimeStateRepository
):
    def __init__(self) -> None:
        super().__init__()
        self.accounting_failed = False

    def account_delivery(self, *args, **kwargs):
        if not self.accounting_failed:
            self.accounting_failed = True
            raise RuntimeError("state bookkeeping unavailable")
        return super().account_delivery(*args, **kwargs)


class StateAssertingDelivery(FakeDelivery):
    def __init__(self, records: InMemoryProactiveDeliveryRepository) -> None:
        super().__init__()
        self.records = records

    def deliver(self, message) -> None:
        record = self.records.get("delivery-1")
        assert record is not None
        assert record.status is DeliveryStatus.DELIVERING
        super().deliver(message)


def make_trigger(
    *,
    signal_id: str = "signal-1",
) -> TriggerSignal:
    return TriggerSignal(
        signal_id=signal_id,
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="Follow up on an important event",
        reason_code="memory.follow_up_due",
        metadata={"priority": 0.8},
    )


def make_runtime(
    *,
    enabled: bool = True,
    generator: object | None = None,
    preference_repository: InMemoryProactivePreferenceRepository | None = None,
    runtime_state_repository: InMemoryProactiveRuntimeStateRepository | None = None,
    delivery_repository: InMemoryProactiveDeliveryRepository | None = None,
    delivery: FakeDelivery | None = None,
) -> tuple[
    ProactiveRuntime,
    InMemoryProactivePreferenceRepository,
    InMemoryProactiveRuntimeStateRepository,
    InMemoryProactiveDeliveryRepository,
    FakeDelivery,
]:
    preferences = preference_repository or InMemoryProactivePreferenceRepository()
    states = runtime_state_repository or InMemoryProactiveRuntimeStateRepository()
    records = delivery_repository or InMemoryProactiveDeliveryRepository()
    delivery_port = delivery or FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        context_builder=StaticContextBuilder(),  # type: ignore[arg-type]
        generator=generator or ConstantGenerator(),  # type: ignore[arg-type]
        delivery=delivery_port,
    )
    runtime = ProactiveRuntime(
        enabled=enabled,
        channel="desktop",
        engine=engine,
        state_service=ProactiveStateService(),
        preference_repository=preferences,
        runtime_state_repository=states,
        delivery_repository=records,
        clock=lambda: NOW,
        id_factory=iter(("delivery-1", "lease-1", "delivery-2", "lease-2")).__next__,
    )
    return runtime, preferences, states, records, delivery_port


def enable_user(
    repository: InMemoryProactivePreferenceRepository,
    *,
    cooldown: timedelta = timedelta(minutes=5),
) -> None:
    repository.save(
        ProactivePreference(
            user_id="user-1",
            enabled=True,
            timezone="UTC",
            allowed_trigger_types={"memory"},
            allowed_channels={"desktop"},
            minimum_cooldown=cooldown,
            daily_budget=3,
            created_at=NOW,
            updated_at=NOW,
        )
    )


@pytest.mark.anyio
async def test_disabled_runtime_suppresses_before_engine_execution() -> None:
    runtime, preferences, _, records, delivery = make_runtime(enabled=False)
    enable_user(preferences)

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.SUPPRESSED
    assert result.reason == "runtime_disabled"
    assert records.get_by_idempotency_key("user-1:signal-1") is None
    assert delivery.messages == ()


@pytest.mark.anyio
async def test_ingress_rejects_invalid_legacy_trigger() -> None:
    runtime, preferences, _, records, delivery = make_runtime()
    enable_user(preferences)
    trigger = TriggerSignal(
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="   ",
        metadata={"priority": 0.8},
    )

    result = await runtime.submit(trigger)

    assert result.status is ProactiveExecutionStatus.SUPPRESSED
    assert result.reason == "invalid_trigger"
    assert records.get_by_idempotency_key(
        f"user-1:{trigger.signal_id}"
    ) is None
    assert delivery.messages == ()


@pytest.mark.anyio
async def test_ingress_requires_structured_reason_code() -> None:
    runtime, preferences, _, records, delivery = make_runtime()
    enable_user(preferences)
    trigger = TriggerSignal(
        user_id="user-1",
        trigger_type=TriggerType.MEMORY,
        reason="legacy internal reason",
        metadata={"priority": 0.8},
    )

    result = await runtime.submit(trigger)

    assert result.status is ProactiveExecutionStatus.SUPPRESSED
    assert result.reason == "invalid_trigger"
    assert records.get_by_idempotency_key(
        f"user-1:{trigger.signal_id}"
    ) is None
    assert delivery.messages == ()


@pytest.mark.anyio
async def test_operational_repository_failure_is_isolated() -> None:
    runtime, _, _, _, delivery = make_runtime()
    runtime.preference_repository = FailingPreferenceRepository()  # type: ignore[assignment]

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.FAILED
    assert result.reason == "runtime_failure"
    assert delivery.messages == ()


@pytest.mark.anyio
async def test_submit_executes_and_records_complete_delivery() -> None:
    runtime, preferences, states, records, delivery = make_runtime()
    enable_user(preferences)

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.DELIVERED
    assert result.delivery_id == "delivery-1"
    assert delivery.messages[0].content == "A gentle check-in"
    record = records.get("delivery-1")
    assert record is not None
    assert record.status is DeliveryStatus.DELIVERED
    state = states.get("user-1", RuntimeScopeType.USER, "user-1")
    assert state is not None
    assert state.delivered_count == 1
    assert state.last_evaluated_at == NOW
    assert state.last_allowed_at == NOW
    assert state.cooldown_until == NOW + timedelta(minutes=5)
    assert state.lease_id is None


@pytest.mark.anyio
async def test_delivery_attempt_is_recorded_before_adapter_call() -> None:
    records = InMemoryProactiveDeliveryRepository()
    delivery = StateAssertingDelivery(records)
    runtime, preferences, _, _, _ = make_runtime(
        delivery_repository=records,
        delivery=delivery,
    )
    enable_user(preferences)

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.DELIVERED


@pytest.mark.anyio
async def test_cooldown_suppresses_a_new_signal() -> None:
    runtime, preferences, _, records, delivery = make_runtime()
    enable_user(preferences)

    first = await runtime.submit(make_trigger())
    second = await runtime.submit(make_trigger(signal_id="signal-2"))

    assert first.status is ProactiveExecutionStatus.DELIVERED
    assert second.status is ProactiveExecutionStatus.SUPPRESSED
    assert second.reason == "cooldown_active"
    assert records.get_by_idempotency_key("user-1:signal-2") is None
    assert len(delivery.messages) == 1


@pytest.mark.anyio
async def test_duplicate_signal_is_idempotently_suppressed() -> None:
    runtime, preferences, _, _, delivery = make_runtime()
    enable_user(preferences, cooldown=timedelta(0))
    trigger = make_trigger()

    first = await runtime.submit(trigger)
    duplicate = await runtime.submit(trigger)

    assert first.status is ProactiveExecutionStatus.DELIVERED
    assert duplicate.status is ProactiveExecutionStatus.SUPPRESSED
    assert duplicate.reason == "duplicate_signal"
    assert len(delivery.messages) == 1


@pytest.mark.anyio
async def test_generator_failure_is_recorded_and_isolated() -> None:
    runtime, preferences, states, records, delivery = make_runtime(
        generator=FailingGenerator(),
    )
    enable_user(preferences)

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.FAILED
    assert result.reason == "execution_failed"
    record = records.get("delivery-1")
    assert record is not None
    assert record.status is DeliveryStatus.FAILED_TERMINAL
    assert record.error_code == "RuntimeError"
    state = states.get("user-1", RuntimeScopeType.USER, "user-1")
    assert state is not None
    assert state.lease_id is None
    assert delivery.messages == ()


@pytest.mark.anyio
async def test_post_delivery_state_failure_keeps_terminal_delivery() -> None:
    states = FailOnceAfterClaimRuntimeStateRepository()
    runtime, preferences, _, records, delivery = make_runtime(
        runtime_state_repository=states,
    )
    enable_user(preferences)

    result = await runtime.submit(make_trigger())

    assert result.status is ProactiveExecutionStatus.FAILED
    assert result.reason == "execution_failed"
    record = records.get("delivery-1")
    assert record is not None
    assert record.status is DeliveryStatus.DELIVERED
    state = states.get("user-1", RuntimeScopeType.USER, "user-1")
    assert state is not None
    assert state.lease_id is None
    assert len(delivery.messages) == 1

    recovered = await runtime.submit(make_trigger(signal_id="signal-2"))
    reconciled = states.get("user-1", RuntimeScopeType.USER, "user-1")

    assert recovered.status is ProactiveExecutionStatus.SUPPRESSED
    assert recovered.reason == "cooldown_active"
    assert reconciled is not None
    assert reconciled.delivered_count == 1
    assert reconciled.cooldown_until == NOW + timedelta(minutes=5)
    assert len(delivery.messages) == 1
