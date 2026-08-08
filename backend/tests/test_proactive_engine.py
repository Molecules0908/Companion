from types import MappingProxyType

import pytest

from app.modules.proactive import (
    DefaultProactivePolicy,
    FakeDelivery,
    ProactiveDecision,
    ProactiveEngine,
    ProactiveMessage,
    TriggerSignal,
    TriggerType,
)


def make_trigger(**overrides) -> TriggerSignal:
    values = {
        "user_id": "user-1",
        "trigger_type": TriggerType.MEMORY,
        "reason": "Remember to ask about the exam",
        "metadata": {},
    }
    values.update(overrides)
    return TriggerSignal(**values)


def test_trigger_signal_is_immutable_and_copies_metadata() -> None:
    metadata = {"priority": 0.8}

    trigger = make_trigger(metadata=metadata)
    metadata["priority"] = 0.1

    assert trigger.trigger_type is TriggerType.MEMORY
    assert trigger.metadata == {"priority": 0.8}
    assert isinstance(trigger.metadata, MappingProxyType)
    with pytest.raises(AttributeError):
        trigger.reason = "changed"
    with pytest.raises(TypeError):
        trigger.metadata["priority"] = 0.2


def test_policy_uses_default_priority_when_missing() -> None:
    decision = DefaultProactivePolicy().decide(make_trigger())

    assert decision == ProactiveDecision(
        should_send=True,
        reason="allowed",
        priority=1.0,
    )


def test_policy_rejects_low_priority() -> None:
    decision = DefaultProactivePolicy().decide(
        make_trigger(metadata={"priority": 0.49})
    )

    assert decision == ProactiveDecision(
        should_send=False,
        reason="priority_too_low",
        priority=0.49,
    )


def test_policy_accepts_priority_boundary() -> None:
    decision = DefaultProactivePolicy().decide(
        make_trigger(metadata={"priority": 0.5})
    )

    assert decision.should_send is True
    assert decision.priority == 0.5


@pytest.mark.parametrize("priority", [True, "high", -0.1, 1.1])
def test_policy_rejects_invalid_priority(priority: object) -> None:
    decision = DefaultProactivePolicy().decide(
        make_trigger(metadata={"priority": priority})
    )

    assert decision == ProactiveDecision(
        should_send=False,
        reason="invalid_trigger",
        priority=0.0,
    )


def test_policy_rejects_empty_trigger() -> None:
    decision = DefaultProactivePolicy().decide(
        make_trigger(reason="   ")
    )

    assert decision == ProactiveDecision(
        should_send=False,
        reason="invalid_trigger",
        priority=1.0,
    )


def test_policy_rejects_silent_trigger() -> None:
    decision = DefaultProactivePolicy().decide(
        make_trigger(metadata={"silent": True, "priority": 0.9})
    )

    assert decision == ProactiveDecision(
        should_send=False,
        reason="silent",
        priority=0.9,
    )


def test_engine_delivers_allowed_trigger_reason() -> None:
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
    )
    trigger = make_trigger(
        trigger_type=TriggerType.RELATIONSHIP,
        reason="I wanted to check in",
    )

    decision = engine.handle(trigger)

    assert decision.should_send is True
    assert delivery.messages == (
        ProactiveMessage(
            user_id="user-1",
            trigger_type=TriggerType.RELATIONSHIP,
            content="I wanted to check in",
        ),
    )


def test_engine_does_not_deliver_rejected_trigger() -> None:
    delivery = FakeDelivery()
    engine = ProactiveEngine(
        policy=DefaultProactivePolicy(),
        delivery=delivery,
    )

    decision = engine.handle(
        make_trigger(metadata={"silent": True})
    )

    assert decision.should_send is False
    assert delivery.messages == ()
