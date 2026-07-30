import sqlite3
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.memory import MemoryItem, MemoryType
from app.modules.memory.in_memory_store import InMemoryMemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.sqlite_store import SQLiteMemoryStore


def test_memory_type_has_three_companion_scopes():
    assert [value.value for value in MemoryType] == [
        "SHORT_TERM",
        "LONG_TERM",
        "RELATIONSHIP",
    ]


def test_memory_item_exposes_immutable_unified_view():
    memory = MemoryItem(
        user_id="user-a",
        key="interest",
        value="用户喜欢猫",
        category="interest",
        memory_type=MemoryType.LONG_TERM,
        importance=0.8,
    )

    assert memory.id == memory.memory_id
    assert memory.type is MemoryType.LONG_TERM
    assert memory.content == "用户喜欢猫"
    with pytest.raises(FrozenInstanceError):
        memory.importance = 0.2


@pytest.mark.parametrize("importance", [-0.01, 1.01])
def test_memory_item_rejects_invalid_importance(importance):
    with pytest.raises(
        ValueError,
        match="Memory importance must be between 0.0 and 1.0",
    ):
        MemoryItem(
            user_id="user-a",
            key="interest",
            value="cats",
            category="interest",
            importance=importance,
        )


def test_service_creates_filters_searches_updates_and_deletes():
    service = MemoryService(InMemoryMemoryStore())
    long_term = service.create_memory(
        "user-a",
        "interest",
        "用户喜欢猫，也喜欢猫",
        "interest",
        memory_type=MemoryType.LONG_TERM,
        importance=0.7,
    )
    relationship = service.create_memory(
        "user-a",
        "milestone",
        "用户第一次完成 Companion 项目",
        "relationship",
        memory_type=MemoryType.RELATIONSHIP,
        importance=0.9,
    )
    service.create_memory(
        "user-b",
        "interest",
        "用户喜欢猫",
        "interest",
    )

    assert service.get_memories(
        "user-a",
        memory_type=MemoryType.RELATIONSHIP,
    ) == [relationship]
    assert service.search_memories("user-a", "猫") == [long_term]

    updated = service.update_memory(
        long_term.memory_id,
        "用户喜欢狗",
        "interest",
        importance=1.0,
    )
    assert updated.importance == 1.0
    assert updated.memory_type is MemoryType.LONG_TERM

    service.delete_memory(relationship.memory_id)
    with pytest.raises(KeyError, match=relationship.memory_id):
        service.get_memory(relationship.memory_id)


@pytest.mark.parametrize(
    "content",
    [
        "password=correct-horse-battery-staple",
        "API_KEY: sk-secret",
        "Bearer abc.def.ghi",
        "access_token=secret-token",
        "my password is hunter2",
        "API key sk-secret",
        "access token abc123",
    ],
)
def test_service_rejects_sensitive_memory_content(content):
    service = MemoryService(InMemoryMemoryStore())

    with pytest.raises(
        ValueError,
        match="Sensitive authentication information",
    ):
        service.create_memory(
            "user-a",
            "note",
            content,
            "profile",
        )

    assert service.list_memories("user-a") == []


def test_id_crud_can_enforce_user_ownership():
    service = MemoryService(InMemoryMemoryStore())
    memory = service.create_memory(
        "user-a",
        "interest",
        "cats",
        "interest",
    )

    with pytest.raises(KeyError, match=memory.memory_id):
        service.get_memory(memory.memory_id, user_id="user-b")
    with pytest.raises(KeyError, match=memory.memory_id):
        service.update_memory(
            memory.memory_id,
            "dogs",
            "interest",
            user_id="user-b",
        )
    with pytest.raises(KeyError, match=memory.memory_id):
        service.delete_memory(
            memory.memory_id,
            user_id="user-b",
        )

    assert service.get_memory(
        memory.memory_id,
        user_id="user-a",
    ) == memory


def test_sqlite_store_migrates_existing_rows(tmp_path):
    path = tmp_path / "legacy-memory.db"
    created_at = datetime(2026, 1, 1, tzinfo=UTC).isoformat()
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE memory_items (
                memory_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO memory_items
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "legacy-id",
                "user-a",
                "name",
                "黄郝辉",
                "profile",
                created_at,
                created_at,
            ),
        )

    restored = SQLiteMemoryStore(path).get("legacy-id")

    assert restored is not None
    assert restored.memory_type is MemoryType.LONG_TERM
    assert restored.importance == 0.5
    assert restored.value == "黄郝辉"
