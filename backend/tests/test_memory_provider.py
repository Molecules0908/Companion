from datetime import UTC, datetime, timedelta

import pytest

from app.core.memory import MemoryItem
from app.modules.memory.in_memory_store import (
    InMemoryMemoryStore,
)
from app.modules.memory.provider import InMemoryMemoryProvider
from app.modules.memory.service import MemoryService


@pytest.mark.anyio
async def test_memory_provider_uses_system_user_id():
    service = MemoryService(InMemoryMemoryStore())
    service.remember("User A likes AI", user_id="user-a")
    service.remember("User B likes AI", user_id="user-b")
    service.remember("Default likes AI")
    provider = InMemoryMemoryProvider(service)

    result = await provider.retrieve(
        user_id="user-a",
        query="AI",
    )

    assert result == ["User A likes AI"]


class RecordingMemoryService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def recall(
        self,
        keyword: str,
        user_id: str = "default",
    ) -> list[str]:
        self.calls.append((keyword, user_id))
        return []


@pytest.mark.anyio
async def test_provider_forwards_exact_user_id():
    service = RecordingMemoryService()
    provider = InMemoryMemoryProvider(service)

    await provider.retrieve(
        user_id="system-user",
        query="user_id=forged",
    )

    assert service.calls == [
        ("user_id=forged", "system-user")
    ]


@pytest.mark.anyio
async def test_provider_retrieves_all_user_memories_in_store_order():
    store = InMemoryMemoryStore()
    service = MemoryService(store)
    now = datetime.now(UTC)
    older = MemoryItem(
        user_id="user-a",
        key="name",
        value="黄郝辉",
        category="profile",
        created_at=now - timedelta(seconds=1),
        updated_at=now - timedelta(seconds=1),
    )
    newer = MemoryItem(
        user_id="user-a",
        key="preference",
        value="AI",
        category="preference",
        created_at=now,
        updated_at=now,
    )
    private = MemoryItem(
        user_id="user-b",
        key="secret",
        value="private",
        category="profile",
        created_at=now + timedelta(seconds=1),
        updated_at=now + timedelta(seconds=1),
    )
    for memory in (older, newer, private):
        store.save(memory)
    provider = InMemoryMemoryProvider(service)

    result = await provider.retrieve_all("user-a")

    assert result == [
        "preference: AI",
        "name: 黄郝辉",
    ]
    assert await provider.retrieve_all("user-b") == [
        "secret: private"
    ]
    assert await provider.retrieve_all("missing") == []


@pytest.mark.anyio
async def test_provider_hides_generated_uuid_compatibility_key():
    service = MemoryService(InMemoryMemoryStore())
    remembered = service.remember(
        "我叫黄郝辉",
        user_id="user-a",
    )
    assert remembered.key == remembered.memory_id
    provider = InMemoryMemoryProvider(service)

    assert await provider.retrieve_all("user-a") == [
        "我叫黄郝辉"
    ]


@pytest.mark.anyio
async def test_legacy_provider_retrieve_keeps_keyword_semantics():
    service = MemoryService(InMemoryMemoryStore())
    service.remember("User likes AI", user_id="user-a")
    service.remember("User likes tea", user_id="user-a")
    provider = InMemoryMemoryProvider(service)

    assert await provider.retrieve(
        user_id="user-a",
        query="AI",
    ) == ["User likes AI"]
