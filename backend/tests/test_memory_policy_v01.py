from dataclasses import FrozenInstanceError

import pytest

from app.memory.extractor import MemoryCandidate
from app.memory.intelligence import MemoryIntelligenceService
from app.memory.policy import DefaultMemoryPolicy, MemoryDecision
from app.memory.service import MemoryService
from app.memory.sqlite_repository import SQLiteMemoryRepository
from app.memory.types import MemoryType


@pytest.mark.parametrize(
    "memory_type",
    [
        MemoryType.IDENTITY,
        MemoryType.PREFERENCE,
        MemoryType.EXPERIENCE,
        MemoryType.RELATIONSHIP,
    ],
)
def test_policy_stores_strict_supported_memory_types(memory_type):
    decision = DefaultMemoryPolicy().decide(
        MemoryCandidate(type=memory_type, content="durable user information")
    )

    assert decision.should_store is True
    assert decision.memory_type is memory_type
    assert 0.0 <= decision.importance <= 1.0


@pytest.mark.parametrize(
    "memory_type",
    [
        MemoryType.FACT,
        MemoryType.INSTRUCTION,
        MemoryType.GOAL,
        MemoryType.HABIT,
    ],
)
def test_policy_rejects_unsupported_and_casual_memory_types(memory_type):
    decision = DefaultMemoryPolicy().decide(
        MemoryCandidate(type=memory_type, content="ordinary chat")
    )

    assert decision.should_store is False
    assert decision.memory_type is memory_type


def test_memory_decision_is_immutable_and_deterministic():
    candidate = MemoryCandidate(
        type=MemoryType.PREFERENCE,
        content="user prefers concise replies",
    )
    policy = DefaultMemoryPolicy()

    first = policy.decide(candidate)
    second = policy.decide(candidate)

    assert first == second == MemoryDecision(
        should_store=True,
        memory_type=MemoryType.PREFERENCE,
        importance=0.75,
    )
    with pytest.raises(FrozenInstanceError):
        first.importance = 0.1


def test_memory_decision_is_exported_from_memory_package():
    from app.memory import MemoryDecision as ExportedMemoryDecision

    assert ExportedMemoryDecision is MemoryDecision


def test_should_save_remains_a_compatibility_entry_point():
    candidate = MemoryCandidate(
        type=MemoryType.PREFERENCE,
        content="user likes tea",
    )
    policy = DefaultMemoryPolicy()

    assert policy.should_save(candidate, 0.8) is True
    assert policy.should_save(candidate, 0.2) is False


def test_intelligence_consumes_decision_type_and_importance(tmp_path):
    class Extractor:
        def extract(self, text):
            del text
            return [
                MemoryCandidate(
                    type=MemoryType.FACT,
                    content="candidate content",
                )
            ]

    class DecisionPolicy:
        def __init__(self):
            self.candidates = []

        def decide(self, candidate):
            self.candidates.append(candidate)
            return MemoryDecision(
                should_store=True,
                memory_type=MemoryType.EXPERIENCE,
                importance=0.66,
            )

        def should_save(self, candidate, importance):
            raise AssertionError("Intelligence must consume MemoryDecision")

    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    policy = DecisionPolicy()
    intelligence = MemoryIntelligenceService(
        service,
        extractor=Extractor(),
        policy=policy,
    )

    created = intelligence.process("user-a", "input")

    assert len(policy.candidates) == 1
    assert created[0].type is MemoryType.EXPERIENCE
    assert created[0].importance == pytest.approx(0.66)
