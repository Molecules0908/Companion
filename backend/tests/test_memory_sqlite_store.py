from datetime import datetime, timedelta, timezone

from app.modules.memory.record import MemoryRecord
from app.modules.memory.sqlite_store import SQLiteMemoryStore


def make_record(
    *,
    memory_id: str,
    user_id: str = "user-001",
    content: str = "User likes AI",
    created_at: datetime | None = None,
    source: str = "manual",
    conversation_id: str | None = None,
) -> MemoryRecord:
    return MemoryRecord(
        memory_id=memory_id,
        user_id=user_id,
        content=content,
        created_at=created_at or datetime.now(timezone.utc),
        source=source,
        conversation_id=conversation_id,
    )


def test_sqlite_store_persists_records_across_instances(tmp_path):
    database_path = tmp_path / "memory.db"
    record = make_record(memory_id="memory-001")
    first_store = SQLiteMemoryStore(database_path)
    first_store.save(record)

    second_store = SQLiteMemoryStore(database_path)
    result = second_store.search(
        user_id="user-001",
        query="AI",
        limit=10,
    )

    assert result == [record]


def test_sqlite_store_creates_database_parent_directory(tmp_path):
    database_path = tmp_path / "data" / "memory.db"

    SQLiteMemoryStore(database_path)

    assert database_path.is_file()


def test_sqlite_store_isolates_records_by_user_id(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.db")
    first = make_record(
        memory_id="memory-001",
        user_id="user-001",
    )
    second = make_record(
        memory_id="memory-002",
        user_id="user-002",
    )
    store.save(first)
    store.save(second)

    result = store.search(
        user_id="user-001",
        query="AI",
        limit=10,
    )

    assert result == [first]


def test_sqlite_store_orders_newest_first_and_respects_limit(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.db")
    now = datetime.now(timezone.utc)
    older = make_record(
        memory_id="memory-001",
        content="older AI memory",
        created_at=now - timedelta(days=1),
    )
    newer = make_record(
        memory_id="memory-002",
        content="newer AI memory",
        created_at=now,
    )
    store.save(older)
    store.save(newer)

    result = store.search(
        user_id="user-001",
        query="ai",
        limit=1,
    )

    assert result == [newer]


def test_sqlite_store_clear_removes_only_one_users_records(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.db")
    first = make_record(
        memory_id="memory-001",
        user_id="user-001",
    )
    second = make_record(
        memory_id="memory-002",
        user_id="user-002",
    )
    store.save(first)
    store.save(second)

    store.clear("user-001")

    assert store.search("user-001", "AI", 10) == []
    assert store.search("user-002", "AI", 10) == [second]


def test_sqlite_store_preserves_conversation_id_and_utc_timestamp(tmp_path):
    store = SQLiteMemoryStore(tmp_path / "memory.db")
    record = make_record(
        memory_id="memory-001",
        source="conversation_turn",
        conversation_id="conversation-001",
    )
    store.save(record)

    result = store.search(
        user_id="user-001",
        query="AI",
        limit=10,
    )

    assert result[0].conversation_id == "conversation-001"
    assert result[0].created_at == record.created_at
    assert result[0].created_at.tzinfo is not None
    assert result[0].created_at.utcoffset() == timedelta(0)
