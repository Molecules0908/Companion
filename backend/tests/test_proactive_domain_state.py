from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.proactive.state import (
    DeliveryCreateResult,
    DeliveryStatus,
    InvalidDeliveryTransition,
    LeaseClaimResult,
    LeaseConflict,
    ProactiveDeliveryRepository,
    ProactiveDeliveryRecord,
    ProactivePreference,
    ProactivePreferenceRepository,
    ProactiveRuntimeState,
    ProactiveRuntimeStateRepository,
    ProactiveStateService,
    RuntimeScopeType,
)


NOW = datetime(2026, 8, 8, 9, 0, tzinfo=UTC)


def test_preference_is_immutable_and_disabled_by_default() -> None:
    preference = ProactivePreference(user_id="user-1")

    assert preference.enabled is False
    assert preference.allowed_trigger_types == frozenset()
    assert preference.allowed_channels == frozenset()

    with pytest.raises(FrozenInstanceError):
        preference.enabled = True  # type: ignore[misc]


def test_preference_normalizes_collection_fields() -> None:
    preference = ProactivePreference(
        user_id=" user-1 ",
        enabled=True,
        allowed_trigger_types={"memory", "time"},
        allowed_channels=["desktop"],
    )

    assert preference.user_id == "user-1"
    assert preference.allowed_trigger_types == frozenset({"memory", "time"})
    assert preference.allowed_channels == frozenset({"desktop"})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("minimum_cooldown", timedelta(seconds=-1)),
        ("daily_budget", -1),
        ("version", -1),
    ],
)
def test_preference_rejects_invalid_limits(field: str, value: object) -> None:
    with pytest.raises((TypeError, ValueError)):
        ProactivePreference(user_id="user-1", **{field: value})


def test_runtime_state_is_immutable_and_validates_scope() -> None:
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
        delivered_count=2,
        updated_at=NOW,
    )

    assert state.delivered_count == 2
    with pytest.raises(FrozenInstanceError):
        state.delivered_count = 3  # type: ignore[misc]

    with pytest.raises(ValueError):
        replace(state, scope_key="")


def test_runtime_state_requires_complete_lease() -> None:
    with pytest.raises(ValueError, match="lease_id and lease_expires_at"):
        ProactiveRuntimeState(
            user_id="user-1",
            scope_type=RuntimeScopeType.USER,
            scope_key="user-1",
            lease_id="lease-1",
        )


def test_delivery_record_is_immutable_and_starts_pending() -> None:
    record = ProactiveDeliveryRecord(
        delivery_id="delivery-1",
        signal_id="signal-1",
        idempotency_key="user-1:signal-1",
        user_id="user-1",
        trigger_type="memory",
        reason_code="memory.follow_up_due",
        channel="desktop",
        created_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        updated_at=NOW,
    )

    assert record.status is DeliveryStatus.PENDING
    assert record.attempt_count == 0
    with pytest.raises(FrozenInstanceError):
        record.status = DeliveryStatus.READY  # type: ignore[misc]


def test_delivery_record_rejects_invalid_lifecycle_values() -> None:
    with pytest.raises(ValueError, match="expires_at"):
        ProactiveDeliveryRecord(
            delivery_id="delivery-1",
            signal_id="signal-1",
            idempotency_key="key-1",
            user_id="user-1",
            trigger_type="memory",
            reason_code="memory.follow_up_due",
            channel="desktop",
            created_at=NOW,
            expires_at=NOW,
            updated_at=NOW,
        )


class CompleteRepository:
    def get(self, *args: object) -> None:
        return None

    def get_by_idempotency_key(self, idempotency_key: str) -> None:
        return None

    def save(self, state: object) -> None:
        return None

    def create_if_absent(self, record: object) -> DeliveryCreateResult:
        return DeliveryCreateResult(created=True, record=record)  # type: ignore[arg-type]

    def list_delivered(self, user_id: str) -> tuple[object, ...]:
        return ()

    def account_delivery(self, *args: object) -> object:
        raise NotImplementedError

    def mutate(self, *args: object) -> object:
        raise NotImplementedError


def test_repository_protocols_are_structural_contracts() -> None:
    repository = CompleteRepository()

    assert isinstance(repository, ProactivePreferenceRepository)
    assert isinstance(repository, ProactiveRuntimeStateRepository)
    assert isinstance(repository, ProactiveDeliveryRepository)


def test_delivery_create_result_exposes_atomic_duplicate_outcome() -> None:
    record = make_delivery_record()

    result = DeliveryCreateResult(created=False, record=record)

    assert result.created is False
    assert result.record is record


@pytest.mark.parametrize(
    "preference",
    [
        None,
        ProactivePreference(user_id="user-1"),
        ProactivePreference(
            user_id="user-1",
            enabled=True,
            paused_until=NOW + timedelta(minutes=1),
            allowed_trigger_types={"memory"},
            allowed_channels={"desktop"},
        ),
        ProactivePreference(
            user_id="user-1",
            enabled=True,
            allowed_trigger_types=set(),
            allowed_channels={"desktop"},
        ),
    ],
)
def test_consent_check_fails_closed(
    preference: ProactivePreference | None,
) -> None:
    assert not ProactiveStateService().has_consent(
        preference,
        trigger_type="memory",
        channel="desktop",
        now=NOW,
    )


def test_consent_check_allows_explicit_unpaused_scope() -> None:
    preference = ProactivePreference(
        user_id="user-1",
        enabled=True,
        paused_until=NOW,
        allowed_trigger_types={"memory"},
        allowed_channels={"desktop"},
    )

    assert ProactiveStateService().has_consent(
        preference,
        trigger_type="memory",
        channel="desktop",
        now=NOW,
    )


def test_cooldown_is_active_only_before_deadline() -> None:
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
        cooldown_until=NOW,
    )
    service = ProactiveStateService()

    assert not service.is_cooldown_active(state, now=NOW)
    assert service.is_cooldown_active(
        replace(state, cooldown_until=NOW + timedelta(seconds=1)),
        now=NOW,
    )


def test_budget_check_requires_available_capacity() -> None:
    preference = ProactivePreference(
        user_id="user-1",
        enabled=True,
        daily_budget=2,
    )
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
        budget_window_start=NOW,
        delivered_count=2,
    )
    service = ProactiveStateService()

    assert not service.has_budget(preference, state, now=NOW)
    assert service.has_budget(
        preference,
        replace(state, delivered_count=1),
        now=NOW,
    )
    assert not service.has_budget(
        replace(preference, daily_budget=0),
        None,
        now=NOW,
    )


def test_budget_check_resets_for_a_new_local_day() -> None:
    preference = ProactivePreference(
        user_id="user-1",
        enabled=True,
        timezone="Asia/Shanghai",
        daily_budget=1,
    )
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
        budget_window_start=datetime(2026, 8, 7, 15, 0, tzinfo=UTC),
        delivered_count=1,
    )

    assert ProactiveStateService().has_budget(preference, state, now=NOW)


def test_quiet_hours_support_cross_midnight_in_user_timezone() -> None:
    preference = ProactivePreference(
        user_id="user-1",
        timezone="Asia/Shanghai",
        quiet_hours=(22, 7),
    )
    service = ProactiveStateService()

    assert service.is_quiet_hours(
        preference,
        now=datetime(2026, 8, 8, 15, 0, tzinfo=UTC),
    )
    assert not service.is_quiet_hours(preference, now=NOW)


def test_preference_rejects_unknown_timezone() -> None:
    with pytest.raises(ValueError, match="timezone"):
        ProactivePreference(user_id="user-1", timezone="Mars/Olympus")


def test_runtime_state_transitions_cooldown_and_budget() -> None:
    service = ProactiveStateService()
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
    )
    cooled_down = service.set_cooldown(
        state,
        until=NOW + timedelta(minutes=5),
        now=NOW,
    )
    recorded = service.record_delivery(
        cooled_down,
        now=NOW,
        timezone="Asia/Shanghai",
    )

    assert cooled_down.cooldown_until == NOW + timedelta(minutes=5)
    assert recorded.delivered_count == 1
    assert recorded.budget_window_start == NOW
    assert recorded.last_delivered_at == NOW


def test_runtime_state_records_evaluation_outcome() -> None:
    service = ProactiveStateService()
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
    )

    evaluated = service.record_evaluation(state, now=NOW, allowed=False)
    allowed = service.record_evaluation(evaluated, now=NOW, allowed=True)

    assert evaluated.last_evaluated_at == NOW
    assert evaluated.last_allowed_at is None
    assert allowed.last_allowed_at == NOW


def make_delivery_record(
    status: DeliveryStatus = DeliveryStatus.PENDING,
) -> ProactiveDeliveryRecord:
    return ProactiveDeliveryRecord(
        delivery_id="delivery-1",
        signal_id="signal-1",
        idempotency_key="user-1:signal-1",
        user_id="user-1",
        trigger_type="memory",
        reason_code="memory.follow_up_due",
        channel="desktop",
        created_at=NOW,
        expires_at=NOW + timedelta(hours=1),
        updated_at=NOW,
        status=status,
        delivered_at=(NOW if status is DeliveryStatus.DELIVERED else None),
    )


def test_delivery_transition_advances_valid_lifecycle() -> None:
    service = ProactiveStateService()
    ready = service.transition_delivery(
        make_delivery_record(),
        DeliveryStatus.READY,
        now=NOW + timedelta(seconds=1),
    )
    delivering = service.transition_delivery(
        ready,
        DeliveryStatus.DELIVERING,
        now=NOW + timedelta(seconds=2),
    )
    delivered = service.transition_delivery(
        delivering,
        DeliveryStatus.DELIVERED,
        now=NOW + timedelta(seconds=3),
        provider_message_id="provider-1",
    )

    assert delivering.attempt_count == 1
    assert delivered.status is DeliveryStatus.DELIVERED
    assert delivered.delivered_at == NOW + timedelta(seconds=3)
    assert delivered.provider_message_id == "provider-1"


def test_retryable_delivery_can_return_to_ready() -> None:
    service = ProactiveStateService()
    retryable = service.transition_delivery(
        replace(
            make_delivery_record(DeliveryStatus.DELIVERING),
            attempt_count=1,
        ),
        DeliveryStatus.FAILED_RETRYABLE,
        now=NOW + timedelta(seconds=1),
        error_code="temporary_failure",
        next_attempt_at=NOW + timedelta(minutes=1),
    )

    ready = service.transition_delivery(
        retryable,
        DeliveryStatus.READY,
        now=NOW + timedelta(minutes=1),
    )

    assert ready.status is DeliveryStatus.READY
    assert ready.next_attempt_at is None
    assert ready.error_code is None


@pytest.mark.parametrize(
    "status",
    [
        DeliveryStatus.DELIVERED,
        DeliveryStatus.FAILED_TERMINAL,
        DeliveryStatus.EXPIRED,
    ],
)
def test_terminal_delivery_state_rejects_transitions(
    status: DeliveryStatus,
) -> None:
    with pytest.raises(InvalidDeliveryTransition):
        ProactiveStateService().transition_delivery(
            make_delivery_record(status),
            DeliveryStatus.READY,
            now=NOW + timedelta(seconds=1),
        )


def test_delivery_transition_rejects_an_invalid_edge() -> None:
    with pytest.raises(InvalidDeliveryTransition):
        ProactiveStateService().transition_delivery(
            make_delivery_record(),
            DeliveryStatus.DELIVERED,
            now=NOW + timedelta(seconds=1),
        )


def test_expired_delivery_must_transition_to_expired() -> None:
    record = replace(
        make_delivery_record(DeliveryStatus.READY),
        expires_at=NOW + timedelta(seconds=1),
    )

    with pytest.raises(InvalidDeliveryTransition, match="expired"):
        ProactiveStateService().transition_delivery(
            record,
            DeliveryStatus.DELIVERING,
            now=NOW + timedelta(seconds=1),
        )

    expired = ProactiveStateService().transition_delivery(
        record,
        DeliveryStatus.EXPIRED,
        now=NOW + timedelta(seconds=1),
    )
    assert expired.status is DeliveryStatus.EXPIRED


def test_delivery_model_rejects_inconsistent_delivered_state() -> None:
    with pytest.raises(ValueError, match="delivered_at"):
        replace(
            make_delivery_record(),
            status=DeliveryStatus.DELIVERED,
        )


def test_retry_schedule_must_not_be_in_the_past() -> None:
    retryable = ProactiveStateService().transition_delivery(
        make_delivery_record(DeliveryStatus.DELIVERING),
        DeliveryStatus.FAILED_RETRYABLE,
        now=NOW + timedelta(seconds=1),
        error_code="temporary_failure",
        next_attempt_at=NOW + timedelta(seconds=2),
    )

    with pytest.raises(ValueError, match="next_attempt_at"):
        ProactiveStateService().transition_delivery(
            retryable,
            DeliveryStatus.READY,
            now=NOW + timedelta(seconds=3),
            next_attempt_at=NOW + timedelta(seconds=2),
        )


def test_retry_backoff_cannot_be_bypassed() -> None:
    service = ProactiveStateService()
    retryable = service.transition_delivery(
        replace(
            make_delivery_record(DeliveryStatus.DELIVERING),
            attempt_count=1,
        ),
        DeliveryStatus.FAILED_RETRYABLE,
        now=NOW + timedelta(seconds=1),
        error_code="temporary_failure",
        next_attempt_at=NOW + timedelta(minutes=1),
    )

    with pytest.raises(InvalidDeliveryTransition, match="retry"):
        service.transition_delivery(
            retryable,
            DeliveryStatus.READY,
            now=NOW + timedelta(seconds=2),
        )


def test_delivery_retries_are_bounded() -> None:
    service = ProactiveStateService(max_delivery_attempts=3)
    delivering = replace(
        make_delivery_record(DeliveryStatus.DELIVERING),
        attempt_count=3,
    )

    with pytest.raises(InvalidDeliveryTransition, match="maximum"):
        service.transition_delivery(
            delivering,
            DeliveryStatus.FAILED_RETRYABLE,
            now=NOW + timedelta(seconds=1),
            error_code="temporary_failure",
            next_attempt_at=NOW + timedelta(minutes=1),
        )


def test_lease_claim_acquires_recovers_and_releases() -> None:
    service = ProactiveStateService()
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
    )

    claimed = service.acquire_lease(
        state,
        lease_id="lease-1",
        expires_at=NOW + timedelta(minutes=1),
        now=NOW,
    )
    conflict = service.acquire_lease(
        claimed.state,
        lease_id="lease-2",
        expires_at=NOW + timedelta(minutes=2),
        now=NOW,
    )
    recovered = service.acquire_lease(
        claimed.state,
        lease_id="lease-2",
        expires_at=NOW + timedelta(minutes=2),
        now=NOW + timedelta(minutes=1),
    )
    released = service.release_lease(
        recovered.state,
        lease_id="lease-2",
        now=NOW + timedelta(minutes=1),
    )

    assert claimed == LeaseClaimResult(acquired=True, state=claimed.state)
    assert conflict.acquired is False
    assert recovered.acquired is True
    assert recovered.state.lease_id == "lease-2"
    assert released.lease_id is None
    assert released.lease_expires_at is None


def test_lease_release_rejects_non_owner() -> None:
    state = ProactiveRuntimeState(
        user_id="user-1",
        scope_type=RuntimeScopeType.USER,
        scope_key="user-1",
        lease_id="lease-1",
        lease_expires_at=NOW + timedelta(minutes=1),
    )

    with pytest.raises(LeaseConflict):
        ProactiveStateService().release_lease(
            state,
            lease_id="lease-2",
            now=NOW,
        )
