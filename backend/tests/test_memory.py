from app.modules.memory.record import MemoryRecord
from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService


def test_memory_save_and_recall():

    store = MemoryStore()

    memory = MemoryService(
        store
    )

    memory.remember(
        MemoryRecord(
            user_id="user-001",
            content="User likes artificial intelligence",
            source="manual",
        )
    )

    result = memory.recall(
        user_id="user-001",
        query="artificial",
        limit=10,
    )

    assert [record.content for record in result] == [
        "User likes artificial intelligence",
    ]


def test_memory_clear():

    store = MemoryStore()

    first = MemoryRecord(
        user_id="user-001",
        content="first memory",
        source="manual",
    )
    second = MemoryRecord(
        user_id="user-002",
        content="second memory",
        source="manual",
    )
    store.save(first)
    store.save(second)

    store.clear("user-001")

    assert store.items == [second]


def test_memory_search_isolated_by_user_id():
    store = MemoryStore()
    first = MemoryRecord(
        user_id="user-001",
        content="User likes AI",
        source="manual",
    )
    second = MemoryRecord(
        user_id="user-002",
        content="User also likes AI",
        source="manual",
    )
    store.save(first)
    store.save(second)

    result = store.search(
        user_id="user-001",
        query="AI",
        limit=10,
    )

    assert result == [first]


def test_memory_search_respects_limit():
    store = MemoryStore()
    first = MemoryRecord(
        user_id="user-001",
        content="first AI memory",
        source="manual",
    )
    second = MemoryRecord(
        user_id="user-001",
        content="second AI memory",
        source="manual",
    )
    store.save(first)
    store.save(second)

    result = store.search(
        user_id="user-001",
        query="AI",
        limit=1,
    )

    assert result == [first]
