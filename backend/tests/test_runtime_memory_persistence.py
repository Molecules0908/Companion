import pytest

from app.core.runtime.builder import build_runtime
from app.memory.sqlite_repository import SQLiteMemoryRepository


@pytest.mark.anyio
async def test_builder_uses_independent_sqlite_memory_store(
    tmp_path,
    monkeypatch,
):
    memory_path = tmp_path / "memory.db"
    task_path = tmp_path / "task.db"
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        str(memory_path),
    )
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(task_path),
    )

    runtime = build_runtime()
    memory_service = runtime.orchestrator.memory.service
    memory_store = memory_service.store
    task_store = runtime.orchestrator.task_service.store

    assert isinstance(memory_store, SQLiteMemoryRepository)
    assert memory_store.database_path == memory_path
    assert task_store.database_path == task_path
    assert memory_store.database_path != task_store.database_path


@pytest.mark.anyio
async def test_runtime_rebuild_restores_user_memory(
    tmp_path,
    monkeypatch,
):
    memory_path = tmp_path / "memory.db"
    task_path = tmp_path / "task.db"
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        str(memory_path),
    )
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(task_path),
    )
    first = build_runtime()
    first.orchestrator.memory.service.remember(
        "User prefers concise answers",
        user_id="user-a",
    )

    second = build_runtime()
    restored = await second.orchestrator.memory.retrieve(
        user_id="user-a",
        query="concise",
    )
    isolated = await second.orchestrator.memory.retrieve(
        user_id="user-b",
        query="concise",
    )

    assert restored == ["User prefers concise answers"]
    assert isolated == []
    assert memory_path.exists()
    assert task_path.exists()
