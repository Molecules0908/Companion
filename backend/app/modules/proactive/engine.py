from inspect import isawaitable
from typing import TYPE_CHECKING

from app.modules.proactive.delivery import ProactiveMessageDeliveryPort
from app.modules.proactive.models import (
    ProactiveDecision,
    ProactiveMessage,
    TriggerSignal,
)
from app.modules.proactive.policy import ProactivePolicy


if TYPE_CHECKING:
    from app.modules.proactive.context_builder import ProactiveContextBuilder
    from app.modules.proactive.generator import ProactiveMessageGenerator


class ProactiveConfigurationError(RuntimeError):
    """Raised when contextual proactive execution is not configured."""


class ProactiveEngine:
    """Evaluate one trigger and deliver one allowed proactive message."""

    def __init__(
        self,
        *,
        policy: ProactivePolicy,
        delivery: ProactiveMessageDeliveryPort,
        context_builder: "ProactiveContextBuilder | None" = None,
        generator: "ProactiveMessageGenerator | None" = None,
    ) -> None:
        self.policy = policy
        self.delivery = delivery
        self.context_builder = context_builder
        self.generator = generator

    def handle(self, trigger: TriggerSignal) -> ProactiveDecision:
        decision = self.policy.decide(trigger)
        if not decision.should_send:
            return decision
        self.delivery.deliver(
            ProactiveMessage(
                user_id=trigger.user_id,
                trigger_type=trigger.trigger_type,
                content=trigger.reason,
            )
        )
        return decision

    async def handle_contextual(
        self,
        trigger: TriggerSignal,
    ) -> ProactiveDecision:
        decision = self.policy.decide(trigger)
        if not decision.should_send:
            return decision
        await self.handle_approved_contextual(trigger)
        return decision

    async def handle_approved_contextual(
        self,
        trigger: TriggerSignal,
    ) -> None:
        """Generate and deliver a trigger already approved by this policy."""

        if self.context_builder is None:
            raise ProactiveConfigurationError(
                "context builder is not configured"
            )
        if self.generator is None:
            raise ProactiveConfigurationError(
                "generator is not configured"
            )
        context = await self.context_builder.build(trigger)
        generated = self.generator.generate(context)
        content = await generated if isawaitable(generated) else generated
        self.delivery.deliver(
            ProactiveMessage(
                user_id=trigger.user_id,
                trigger_type=trigger.trigger_type,
                content=content,
            )
        )
