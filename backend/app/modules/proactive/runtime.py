from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
import logging
from typing import Protocol, runtime_checkable
from uuid import uuid4

from app.modules.proactive.engine import ProactiveEngine
from app.modules.proactive.models import (
    ProactiveDecision,
    TriggerSignal,
    TriggerType,
)
from app.modules.proactive.state import (
    DeliveryStatus,
    ProactiveDeliveryRecord,
    ProactiveDeliveryRepository,
    ProactivePreferenceRepository,
    ProactiveRuntimeState,
    ProactiveRuntimeStateRepository,
    ProactiveStateService,
    RuntimeScopeType,
)


logger = logging.getLogger(__name__)


class ProactiveExecutionStatus(str, Enum):
    SUPPRESSED = "suppressed"
    DELIVERED = "delivered"
    FAILED = "failed"


@dataclass(frozen=True, slots=True, kw_only=True)
class ProactiveExecutionResult:
    status: ProactiveExecutionStatus
    reason: str
    delivery_id: str | None = None
    decision: ProactiveDecision | None = None


@runtime_checkable
class ProactiveTriggerIngress(Protocol):
    async def submit(self, trigger: TriggerSignal) -> ProactiveExecutionResult: ...


class ProactiveRuntime:
    """State-aware application boundary for one proactive execution."""

    def __init__(
        self,
        *,
        enabled: bool,
        channel: str,
        engine: ProactiveEngine,
        state_service: ProactiveStateService,
        preference_repository: ProactivePreferenceRepository,
        runtime_state_repository: ProactiveRuntimeStateRepository,
        delivery_repository: ProactiveDeliveryRepository,
        clock=lambda: datetime.now(UTC),
        id_factory=lambda: str(uuid4()),
        delivery_ttl: timedelta = timedelta(hours=1),
        lease_ttl: timedelta = timedelta(minutes=5),
    ) -> None:
        self.enabled = enabled
        self.channel = channel
        self.engine = engine
        self.state_service = state_service
        self.preference_repository = preference_repository
        self.runtime_state_repository = runtime_state_repository
        self.delivery_repository = delivery_repository
        self.clock = clock
        self.id_factory = id_factory
        self.delivery_ttl = delivery_ttl
        self.lease_ttl = lease_ttl

    async def submit(self, trigger: TriggerSignal) -> ProactiveExecutionResult:
        if not isinstance(trigger, TriggerSignal):
            raise TypeError("trigger must be a TriggerSignal")
        if (
            not isinstance(trigger.user_id, str)
            or not trigger.user_id.strip()
            or not isinstance(trigger.reason, str)
            or not trigger.reason.strip()
            or not isinstance(trigger.trigger_type, TriggerType)
            or not isinstance(trigger.reason_code, str)
            or not trigger.reason_code.strip()
        ):
            return self._suppressed("invalid_trigger")
        try:
            return await self._execute(trigger)
        except Exception as error:
            logger.exception(
                "Proactive runtime execution failed",
                extra={"error_type": type(error).__name__},
            )
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.FAILED,
                reason="runtime_failure",
            )

    async def _execute(
        self,
        trigger: TriggerSignal,
    ) -> ProactiveExecutionResult:
        if not self.enabled:
            return self._suppressed("runtime_disabled")

        now = self.clock()
        preference = self.preference_repository.get(trigger.user_id)
        if not self.state_service.has_consent(
            preference,
            trigger_type=trigger.trigger_type.value,
            channel=self.channel,
            now=now,
        ):
            return self._suppressed("consent_required")
        if preference is None:
            return self._suppressed("consent_required")
        if self.state_service.is_quiet_hours(preference, now=now):
            return self._suppressed("quiet_hours")

        self._reconcile_delivered(trigger.user_id, preference, now)

        state = self.runtime_state_repository.get(
            trigger.user_id,
            RuntimeScopeType.USER,
            trigger.user_id,
        )
        if self.state_service.is_cooldown_active(state, now=now):
            self._record_evaluation(trigger.user_id, now, allowed=False)
            return self._suppressed("cooldown_active")
        if not self.state_service.has_budget(preference, state, now=now):
            self._record_evaluation(trigger.user_id, now, allowed=False)
            return self._suppressed("budget_exhausted")

        delivery_id = self.id_factory()
        record = ProactiveDeliveryRecord(
            delivery_id=delivery_id,
            signal_id=trigger.signal_id,
            idempotency_key=f"{trigger.user_id}:{trigger.signal_id}",
            user_id=trigger.user_id,
            trigger_type=trigger.trigger_type.value,
            reason_code=(
                trigger.reason_code
                or f"{trigger.trigger_type.value}.unspecified"
            ),
            subject_type=trigger.subject_type,
            subject_id=trigger.subject_id,
            channel=self.channel,
            created_at=now,
            expires_at=now + self.delivery_ttl,
            updated_at=now,
        )
        created = self.delivery_repository.create_if_absent(record)
        if not created.created:
            return self._suppressed(
                "duplicate_signal",
                delivery_id=created.record.delivery_id,
            )

        lease_id = self.id_factory()
        acquired = False

        def claim(
            current: ProactiveRuntimeState | None,
        ) -> ProactiveRuntimeState:
            nonlocal acquired
            base = current or ProactiveRuntimeState(
                user_id=trigger.user_id,
                scope_type=RuntimeScopeType.USER,
                scope_key=trigger.user_id,
                updated_at=now,
            )
            result = self.state_service.acquire_lease(
                base,
                lease_id=lease_id,
                expires_at=now + self.lease_ttl,
                now=now,
            )
            acquired = result.acquired
            return self.state_service.record_evaluation(
                result.state,
                now=now,
                allowed=acquired,
            )

        self.runtime_state_repository.mutate(
            trigger.user_id,
            RuntimeScopeType.USER,
            trigger.user_id,
            claim,
        )
        if not acquired:
            self._fail_record(record.delivery_id, now, "lease_conflict")
            return self._suppressed("lease_conflict", delivery_id=delivery_id)

        self._transition(record.delivery_id, DeliveryStatus.READY, now)
        try:
            decision = self.engine.policy.decide(trigger)
        except Exception as error:
            self._safe_fail_record(
                record.delivery_id,
                now,
                type(error).__name__,
            )
            self._safe_release(trigger.user_id, lease_id, now)
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.FAILED,
                reason="execution_failed",
                delivery_id=delivery_id,
            )
        if not decision.should_send:
            self._safe_fail_record(
                record.delivery_id,
                now,
                f"policy_{decision.reason}",
            )
            self._safe_release(trigger.user_id, lease_id, now)
            return self._suppressed(
                decision.reason,
                delivery_id=delivery_id,
                decision=decision,
            )

        try:
            self._transition(
                record.delivery_id,
                DeliveryStatus.DELIVERING,
                now,
            )
        except Exception as error:
            self._safe_fail_record(
                record.delivery_id,
                now,
                type(error).__name__,
            )
            self._safe_release(trigger.user_id, lease_id, now)
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.FAILED,
                reason="execution_failed",
                delivery_id=delivery_id,
            )
        delivery_completed = False
        delivery_committed = False
        try:
            await self.engine.handle_approved_contextual(trigger)
            delivery_completed = True
            self._transition(record.delivery_id, DeliveryStatus.DELIVERED, now)
            delivery_committed = True
            self._record_success(
                trigger.user_id,
                preference,
                lease_id,
                record.delivery_id,
                now,
            )
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.DELIVERED,
                reason="delivered",
                delivery_id=delivery_id,
                decision=decision,
            )
        except Exception as error:
            if not delivery_completed and not delivery_committed:
                self._safe_fail_record(
                    record.delivery_id,
                    now,
                    type(error).__name__,
                )
            self._safe_release(trigger.user_id, lease_id, now)
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.FAILED,
                reason="execution_failed",
                delivery_id=delivery_id,
            )

    def _record_success(
        self,
        user_id,
        preference,
        lease_id,
        delivery_id,
        now,
    ) -> None:
        def transition(state):
            if state is None:
                raise RuntimeError("runtime state is missing after lease claim")
            result = self.state_service.record_delivery(
                state,
                now=now,
                timezone=preference.timezone,
            )
            result = self.state_service.set_cooldown(
                result,
                until=now + preference.minimum_cooldown,
                now=now,
            )
            return self.state_service.release_lease(
                result,
                lease_id=lease_id,
                now=now,
            )

        self.runtime_state_repository.account_delivery(
            user_id,
            delivery_id,
            transition,
        )

    def _reconcile_delivered(self, user_id, preference, now) -> None:
        for record in self.delivery_repository.list_delivered(user_id):
            def transition(state):
                base = state or ProactiveRuntimeState(
                    user_id=user_id,
                    scope_type=RuntimeScopeType.USER,
                    scope_key=user_id,
                    updated_at=now,
                )
                result = self.state_service.record_delivery(
                    base,
                    now=record.delivered_at or now,
                    timezone=preference.timezone,
                )
                cooldown_until = (
                    (record.delivered_at or now)
                    + preference.minimum_cooldown
                )
                if cooldown_until <= now:
                    return result
                return self.state_service.set_cooldown(
                    result,
                    until=cooldown_until,
                    now=now,
                )

            self.runtime_state_repository.account_delivery(
                user_id,
                record.delivery_id,
                transition,
            )

    def _record_evaluation(
        self,
        user_id: str,
        now: datetime,
        *,
        allowed: bool,
    ) -> None:
        def transition(state):
            base = state or ProactiveRuntimeState(
                user_id=user_id,
                scope_type=RuntimeScopeType.USER,
                scope_key=user_id,
                updated_at=now,
            )
            return self.state_service.record_evaluation(
                base,
                now=now,
                allowed=allowed,
            )

        self.runtime_state_repository.mutate(
            user_id,
            RuntimeScopeType.USER,
            user_id,
            transition,
        )

    def _release(self, user_id: str, lease_id: str, now: datetime) -> None:
        def transition(state):
            if state is None:
                raise RuntimeError("runtime state is missing after lease claim")
            return self.state_service.release_lease(
                state,
                lease_id=lease_id,
                now=now,
            )

        self.runtime_state_repository.mutate(
            user_id,
            RuntimeScopeType.USER,
            user_id,
            transition,
        )

    def _safe_release(
        self,
        user_id: str,
        lease_id: str,
        now: datetime,
    ) -> None:
        try:
            self._release(user_id, lease_id, now)
        except Exception:
            logger.exception("Proactive lease release failed")

    def _transition(self, delivery_id, status, now, *, error_code=None):
        def transition(record):
            if record is None:
                raise RuntimeError("delivery record is missing")
            return self.state_service.transition_delivery(
                record,
                status,
                now=now,
                error_code=error_code,
            )

        return self.delivery_repository.mutate(delivery_id, transition)

    def _fail_record(self, delivery_id: str, now: datetime, error_code: str) -> None:
        self._transition(
            delivery_id,
            DeliveryStatus.FAILED_TERMINAL,
            now,
            error_code=error_code,
        )

    def _safe_fail_record(
        self,
        delivery_id: str,
        now: datetime,
        error_code: str,
    ) -> None:
        try:
            self._fail_record(delivery_id, now, error_code)
        except Exception:
            logger.exception("Proactive failure record update failed")

    @staticmethod
    def _suppressed(
        reason: str,
        *,
        delivery_id: str | None = None,
        decision: ProactiveDecision | None = None,
    ) -> ProactiveExecutionResult:
        return ProactiveExecutionResult(
            status=ProactiveExecutionStatus.SUPPRESSED,
            reason=reason,
            delivery_id=delivery_id,
            decision=decision,
        )
