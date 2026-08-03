from dataclasses import FrozenInstanceError

import pytest

from app.memory.extractor import RuleBasedMemoryExtractor
from app.memory.importance import RuleBasedImportanceEvaluator
from app.memory.intelligence import MemoryIntelligenceService
from app.memory.lifecycle import MemoryLifecycleService
from app.memory.policy import DefaultMemoryPolicy
from app.memory.service import MemoryService
from app.memory.sqlite_repository import SQLiteMemoryRepository
from app.memory.types import MemoryType


@pytest.mark.parametrize(
    ("text", "expected_type"),
    [
        ("我叫小明", MemoryType.IDENTITY),
        ("我喜欢猫", MemoryType.PREFERENCE),
        ("我的目标是完成 Companion", MemoryType.GOAL),
        ("我每天早晨跑步", MemoryType.HABIT),
        ("小红是我的妹妹", MemoryType.RELATIONSHIP),
    ],
)
def test_rule_extractor_finds_long_term_candidates(text, expected_type):
    candidate = RuleBasedMemoryExtractor().extract(text)[0]

    assert candidate.type is expected_type
    assert candidate.content == text
    with pytest.raises(FrozenInstanceError):
        candidate.content = "changed"


@pytest.mark.parametrize("text", ["", "嗯", "好的", "今天天气不错"])
def test_rule_extractor_ignores_meaningless_or_temporary_text(text):
    assert RuleBasedMemoryExtractor().extract(text) == []


def test_importance_evaluator_scores_reusable_user_information():
    candidate = RuleBasedMemoryExtractor().extract("我的目标是完成 Companion")[0]

    score = RuleBasedImportanceEvaluator().evaluate(candidate)

    assert 0.6 <= score <= 1


def test_default_policy_rejects_temporary_and_low_value_candidates():
    extractor = RuleBasedMemoryExtractor()
    policy = DefaultMemoryPolicy()
    lasting = extractor.extract("我喜欢猫")[0]

    assert policy.should_save(lasting, 0.8) is True
    assert policy.should_save(lasting, 0.2) is False


def test_lifecycle_reinforces_and_records_decay(tmp_path):
    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    memory = service.create_memory(
        type=MemoryType.PREFERENCE,
        content="我喜欢猫",
        importance=0.6,
        user_id="user-a",
    )
    lifecycle = MemoryLifecycleService(service)

    reinforced = lifecycle.reinforce(memory.id, amount=0.2)
    decayed = lifecycle.decay(memory.id, amount=0.1)

    assert memory.importance == 0.6
    assert reinforced.importance == pytest.approx(0.8)
    assert reinforced.metadata["reinforcement_count"] == 1
    assert decayed.importance == pytest.approx(0.7)
    assert decayed.metadata["decay_count"] == 1


def test_intelligence_saves_then_reinforces_duplicate(tmp_path):
    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    intelligence = MemoryIntelligenceService(service)

    created = intelligence.process("user-a", "我喜欢猫")
    repeated = intelligence.process("user-a", "我喜欢猫")

    assert len(created) == 1
    assert repeated[0].id == created[0].id
    assert len(service.list_memories("user-a")) == 1
    assert repeated[0].metadata["reinforcement_count"] == 1
