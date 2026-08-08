from dataclasses import replace
from datetime import datetime
from zoneinfo import ZoneInfo

from app.modules.proactive.state.models import (
    DeliveryStatus,
    LeaseClaimResult,
    ProactiveDeliveryRecord,
    ProactivePreference,
    ProactiveRuntimeState,
)


class InvalidDeliveryTransition(ValueError):
    """Raised when a delivery lifecycle edge is not permitted."""


class LeaseConflict(ValueError):
    """Raised when a lease operation is attempted by a non-owner."""


class ProactiveStateService:
    """Pure domain rules for proactive operational state."""

    _DELIVERY_TRANSITIONS = {
        DeliveryStatus.PENDING: frozenset(
            {
                DeliveryStatus.READY,
                DeliveryStatus.FAILED_TERMINAL,
                DeliveryStatus.EXPIRED,
            }
        ),
        DeliveryStatus.READY: frozenset(
            {
                DeliveryStatus.DELIVERING,
                DeliveryStatus.FAILED_TERMINAL,
                DeliveryStatus.EXPIRED,
            }
        ),
        DeliveryStatus.DELIVERING: frozenset(
            {
                DeliveryStatus.DELIVERED,
                DeliveryStatus.FAILED_RETRYABLE,
                DeliveryStatus.FAILED_TERMINAL,
                DeliveryStatus.EXPIRED,
            }
        ),
        DeliveryStatus.FAILED_RETRYABLE: frozenset(
            {
                DeliveryStatus.READY,
                DeliveryStatus.FAILED_TERMINAL,
                DeliveryStatus.EXPIRED,
            }
        ),
        DeliveryStatus.DELIVERED: frozenset(),
        DeliveryStatus.FAILED_TERMINAL: frozenset(),
        DeliveryStatus.EXPIRED: frozenset(),
    }

    def __init__(self, *, max_delivery_attempts: int = 3) -> None:
        if (
            isinstance(max_delivery_attempts, bool)
            or not isinstance(max_delivery_attempts, int)
            or max_delivery_attempts < 1
        ):
            raise ValueError("max_delivery_attempts must be a positive integer")
        self.max_delivery_attempts = max_delivery_attempts

    def has_consent(
        self,
        preference: ProactivePreference | None,
        *,
        trigger_type: str,
        channel: str,
        now: datetime,
    ) -> bool:
        if preference is None or not preference.enabled:
            return False
        if preference.paused_until is not None and now < preference.paused_until:
            return False
        return (
            trigger_type in preference.allowed_trigger_types
            and channel in preference.allowed_channels
        )

    def is_cooldown_active(
        self,
        state: ProactiveRuntimeState | None,
        *,
        now: datetime,
    ) -> bool:
        return (
            state is not None
            and state.cooldown_until is not None
            and now < state.cooldown_until
        )

    def is_quiet_hours(
        self,
        preference: ProactivePreference,
        *,
        now: datetime,
    ) -> bool:
        if preference.quiet_hours is None:
            return False
        local_hour = now.astimezone(ZoneInfo(preference.timezone)).hour
        start, end = preference.quiet_hours
        if start == end:
            return True
        if start < end:
            return start <= local_hour < end
        return local_hour >= start or local_hour < end

    def has_budget(
        self,
        preference: ProactivePreference,
        state: ProactiveRuntimeState | None,
        *,
        now: datetime,
    ) -> bool:
        delivered_count = 0
        if state is not None and state.budget_window_start is not None:
            timezone = ZoneInfo(preference.timezone)
            window_date = state.budget_window_start.astimezone(timezone).date()
            if window_date == now.astimezone(timezone).date():
                delivered_count = state.delivered_count
        return delivered_count < preference.daily_budget

    def set_cooldown(
        self,
        state: ProactiveRuntimeState,
        *,
        until: datetime,
        now: datetime,
    ) -> ProactiveRuntimeState:
        if until < now:
            raise ValueError("cooldown deadline must not be before now")
        return replace(state, cooldown_until=until, updated_at=now)

    def record_evaluation(
        self,
        state: ProactiveRuntimeState,
        *,
        now: datetime,
        allowed: bool,
    ) -> ProactiveRuntimeState:
        if not isinstance(allowed, bool):
            raise TypeError("allowed must be a boolean")
        return replace(
            state,
            last_evaluated_at=now,
            last_allowed_at=(now if allowed else state.last_allowed_at),
            updated_at=now,
        )

    def record_delivery(
        self,
        state: ProactiveRuntimeState,
        *,
        now: datetime,
        timezone: str,
    ) -> ProactiveRuntimeState:
        zone = ZoneInfo(timezone)
        same_window = (
            state.budget_window_start is not None
            and state.budget_window_start.astimezone(zone).date()
            == now.astimezone(zone).date()
        )
        return replace(
            state,
            last_delivered_at=now,
            budget_window_start=(state.budget_window_start if same_window else now),
            delivered_count=(state.delivered_count + 1 if same_window else 1),
            updated_at=now,
        )

    def acquire_lease(
        self,
        state: ProactiveRuntimeState,
        *,
        lease_id: str,
        expires_at: datetime,
        now: datetime,
    ) -> LeaseClaimResult:
        if expires_at <= now:
            raise ValueError("lease expiry must be after now")
        if (
            state.lease_id is not None
            and state.lease_expires_at is not None
            and now < state.lease_expires_at
        ):
            return LeaseClaimResult(
                acquired=state.lease_id == lease_id,
                state=state,
            )
        return LeaseClaimResult(
            acquired=True,
            state=replace(
                state,
                lease_id=lease_id,
                lease_expires_at=expires_at,
                updated_at=now,
            ),
        )

    def release_lease(
        self,
        state: ProactiveRuntimeState,
        *,
        lease_id: str,
        now: datetime,
    ) -> ProactiveRuntimeState:
        if state.lease_id != lease_id:
            raise LeaseConflict("lease can only be released by its owner")
        return replace(
            state,
            lease_id=None,
            lease_expires_at=None,
            updated_at=now,
        )

    def transition_delivery(
        self,
        record: ProactiveDeliveryRecord,
        target: DeliveryStatus,
        *,
        now: datetime,
        next_attempt_at: datetime | None = None,
        provider_message_id: str | None = None,
        error_code: str | None = None,
    ) -> ProactiveDeliveryRecord:
        if not isinstance(target, DeliveryStatus):
            raise TypeError("target must be a DeliveryStatus")
        if target not in self._DELIVERY_TRANSITIONS[record.status]:
            raise InvalidDeliveryTransition(
                f"cannot transition delivery from {record.status.value} "
                f"to {target.value}"
            )
        if now >= record.expires_at and target is not DeliveryStatus.EXPIRED:
            raise InvalidDeliveryTransition(
                "expired delivery must transition to expired"
            )
        if (
            record.status is DeliveryStatus.FAILED_RETRYABLE
            and target is DeliveryStatus.READY
            and (
                record.next_attempt_at is None
                or now < record.next_attempt_at
            )
        ):
            raise InvalidDeliveryTransition("retry backoff has not elapsed")
        if target is DeliveryStatus.FAILED_RETRYABLE:
            if record.attempt_count >= self.max_delivery_attempts:
                raise InvalidDeliveryTransition(
                    "maximum delivery attempts reached"
                )
            if next_attempt_at is None or error_code is None:
                raise ValueError(
                    "retryable delivery requires next_attempt_at and error_code"
                )
        elif next_attempt_at is not None:
            raise ValueError(
                "next_attempt_at is only valid for retryable delivery"
            )
        if next_attempt_at is not None and next_attempt_at < now:
            raise ValueError("next_attempt_at must not be before now")

        attempt_count = record.attempt_count
        if target is DeliveryStatus.DELIVERING:
            attempt_count += 1

        return replace(
            record,
            status=target,
            attempt_count=attempt_count,
            next_attempt_at=next_attempt_at,
            delivered_at=(now if target is DeliveryStatus.DELIVERED else None),
            provider_message_id=(
                provider_message_id
                if target is DeliveryStatus.DELIVERED
                else None
            ),
            error_code=(
                error_code
                if target
                in {
                    DeliveryStatus.FAILED_RETRYABLE,
                    DeliveryStatus.FAILED_TERMINAL,
                }
                else None
            ),
            updated_at=now,
        )
