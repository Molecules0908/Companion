from app.modules.memory.record import MemoryRecord
from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider


import pytest


@pytest.mark.anyio
async def test_memory_provider_retrieve():

    store = MemoryStore()

    service = MemoryService(
        store
    )

    service.remember(
        MemoryRecord(
            user_id="001",
            content="User likes AI",
            source="manual",
        )
    )
    service.remember(
        MemoryRecord(
            user_id="002",
            content="Other user likes AI",
            source="manual",
        )
    )

    provider = InMemoryMemoryProvider(
        service
    )

    result = await provider.retrieve(
        user_id="001",
        query="AI",
    )

    assert result == [
        "User likes AI",
    ]
