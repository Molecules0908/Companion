from app.modules.memory.in_memory_store import (
    InMemoryMemoryStore,
)
from app.modules.memory.service import MemoryService


def test_memory_save_and_recall_legacy_defaults():
    memory = MemoryService(InMemoryMemoryStore())

    saved = memory.remember(
        "User likes artificial intelligence"
    )
    result = memory.recall("artificial")

    assert saved.user_id == "default"
    assert result == [
        "User likes artificial intelligence"
    ]


def test_in_memory_store_items_remain_clearable_for_tests():
    store = InMemoryMemoryStore()
    MemoryService(store).remember("temporary memory")

    store.items.clear()

    assert store.items == []
