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
        "User likes AI"
    )

    provider = InMemoryMemoryProvider(
        service
    )

    result = await provider.retrieve(
        user_id="001",
        query="AI",
    )

    assert result == [
        "User likes AI"
    ]