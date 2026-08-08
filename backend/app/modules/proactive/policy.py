from math import isfinite
from typing import Protocol

from app.modules.proactive.models import ProactiveDecision, TriggerSignal


class ProactivePolicy(Protocol):
    def decide(self, trigger: TriggerSignal) -> ProactiveDecision: ...


class DefaultProactivePolicy:
    """Deterministic v0.1 permission policy for proactive messages."""

    MINIMUM_PRIORITY = 0.5

    def decide(self, trigger: TriggerSignal) -> ProactiveDecision:
        priority = self._priority(trigger)
        if priority is None:
            return ProactiveDecision(
                should_send=False,
                reason="invalid_trigger",
                priority=0.0,
            )
        if not self._is_valid(trigger):
            return ProactiveDecision(
                should_send=False,
                reason="invalid_trigger",
                priority=priority,
            )
        if trigger.metadata.get("silent") is True:
            return ProactiveDecision(
                should_send=False,
                reason="silent",
                priority=priority,
            )
        if priority < self.MINIMUM_PRIORITY:
            return ProactiveDecision(
                should_send=False,
                reason="priority_too_low",
                priority=priority,
            )
        return ProactiveDecision(
            should_send=True,
            reason="allowed",
            priority=priority,
        )

    @staticmethod
    def _is_valid(trigger: TriggerSignal) -> bool:
        return (
            isinstance(trigger, TriggerSignal)
            and isinstance(trigger.user_id, str)
            and bool(trigger.user_id.strip())
            and isinstance(trigger.reason, str)
            and bool(trigger.reason.strip())
        )

    @staticmethod
    def _priority(trigger: TriggerSignal) -> float | None:
        value = trigger.metadata.get("priority", 1.0)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        priority = float(value)
        if not isfinite(priority) or not 0.0 <= priority <= 1.0:
            return None
        return priority
