from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService


def test_memory_save_and_recall():

    store = MemoryStore()

    memory = MemoryService(
        store
    )

    memory.remember(
        "User likes artificial intelligence"
    )

    result = memory.recall(
        "artificial"
    )

    assert result == [
        "User likes artificial intelligence"
    ]


def test_memory_clear():

    store = MemoryStore()

    store.save(
        "temporary memory"
    )

    store.clear()

    assert store.items == []