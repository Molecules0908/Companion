from datetime import UTC, datetime, timedelta

import pytest

from app.memory.models import Memory
from app.memory.provider import AgentMemoryProvider
from app.memory.retrieval import MemoryRetriever
from app.memory.types import MemoryType


NOW = datetime(2026, 8, 6, tzinfo=UTC)


def make_memory(
    memory_id: str,
    content: str,
    *,
    memory_type: MemoryType = MemoryType.EXPERIENCE,
    importance: float = 0.5,
    age_days: int = 0,
) -> Memory:
    updated_at = NOW - timedelta(days=age_days)
    return Memory(
        id=memory_id,
        type=memory_type,
        content=content,
        importance=importance,
        created_at=updated_at,
        updated_at=updated_at,
        metadata={"user_id": "user-a"},
    )


def test_keyword_relevant_memory_ranks_before_unrelated_memory():
    relevant = make_memory("relevant", "user likes jazz music")
    unrelated = make_memory(
        "unrelated",
        "user owns a bicycle",
        importance=1.0,
    )

    result = MemoryRetriever(clock=lambda: NOW).retrieve(
        "recommend jazz music",
        [unrelated, relevant],
    )

    assert result == [relevant, unrelated]


def test_importance_breaks_otherwise_equal_ranking():
    lower = make_memory("lower", "user likes jazz", importance=0.4)
    higher = make_memory("higher", "user likes jazz", importance=0.9)

    result = MemoryRetriever(clock=lambda: NOW).retrieve(
        "jazz",
        [lower, higher],
    )

    assert result == [higher, lower]


def test_recency_breaks_otherwise_equal_ranking():
    older = make_memory("older", "important event", age_days=60)
    newer = make_memory("newer", "important event", age_days=1)

    result = MemoryRetriever(clock=lambda: NOW).retrieve(
        "event",
        [older, newer],
    )

    assert result == [newer, older]


def test_memory_type_weight_affects_ranking():
    event = make_memory(
        "event",
        "user detail",
        memory_type=MemoryType.EXPERIENCE,
    )
    profile = make_memory(
        "profile",
        "user detail",
        memory_type=MemoryType.IDENTITY,
    )

    result = MemoryRetriever(clock=lambda: NOW).retrieve(
        "detail",
        [event, profile],
    )

    assert result == [profile, event]


def test_limit_and_stable_tie_breaking_are_applied():
    same_time = NOW - timedelta(days=2)
    values = [
        Memory(
            id=memory_id,
            type=MemoryType.PREFERENCE,
            content="same content",
            importance=0.8,
            created_at=same_time,
            updated_at=same_time,
        )
        for memory_id in ("c", "a", "b")
    ]

    result = MemoryRetriever(clock=lambda: NOW).retrieve(
        "same",
        values,
        limit=2,
    )

    assert [memory.id for memory in result] == ["a", "b"]


@pytest.mark.anyio
async def test_provider_uses_retriever_and_formats_ranked_results():
    memories = [
        make_memory("tea", "user likes tea", memory_type=MemoryType.PREFERENCE),
        make_memory("jazz", "user likes jazz", memory_type=MemoryType.PREFERENCE),
    ]

    class Service:
        def __init__(self):
            self.user_ids = []

        def list_memories(self, user_id):
            self.user_ids.append(user_id)
            return list(memories)

    class Retriever:
        def __init__(self):
            self.calls = []

        def retrieve(self, query, values, limit=5):
            self.calls.append((query, values, limit))
            return [values[1]]

    service = Service()
    retriever = Retriever()
    provider = AgentMemoryProvider(service, retriever=retriever)

    result = await provider.retrieve("user-a", "jazz", limit=1)

    assert result == ["[preference] user likes jazz"]
    assert service.user_ids == ["user-a"]
    assert retriever.calls == [("jazz", memories, 1)]
