from pathlib import Path
import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.runtime.builder import build_runtime
from app.memory.models import Memory
from app.memory.provider import AgentMemoryProvider
from app.memory.repository import MemoryRepository
from app.memory.service import MemoryService
from app.memory.sqlite_repository import SQLiteMemoryRepository
from app.memory.types import MemoryType
from app.modules.memory.service import MemoryService as LegacyMemoryService
from app.modules.memory.sqlite_store import SQLiteMemoryStore


def make_memory(
    content: str,
    *,
    memory_type: MemoryType = MemoryType.FACT,
    importance: float = 0.5,
    user_id: str = "user-a",
) -> Memory:
    return Memory(
        type=memory_type,
        content=content,
        importance=importance,
        metadata={"user_id": user_id, "tags": ["test"]},
    )


def test_repository_contract_is_runtime_checkable() -> None:
    assert getattr(MemoryRepository, "_is_runtime_protocol", False)


def test_sqlite_repository_persists_and_restores_memory(tmp_path: Path) -> None:
    path = tmp_path / "memory.db"
    memory = make_memory("用户喜欢猫")

    SQLiteMemoryRepository(path).save(memory)
    restored = SQLiteMemoryRepository(path).get(memory.id)

    assert restored == memory
    assert restored is not None
    assert restored.metadata["tags"] == ("test",)


def test_sqlite_repository_searches_by_keyword_user_and_importance(
    tmp_path: Path,
) -> None:
    repository = SQLiteMemoryRepository(tmp_path / "memory.db")
    repository.save(make_memory("用户喜欢猫", importance=0.6))
    repository.save(make_memory("用户非常喜欢猫", importance=0.9))
    repository.save(make_memory("另一个用户喜欢猫", user_id="user-b"))
    repository.save(make_memory("用户喜欢狗", importance=1.0))

    results = repository.search("猫", user_id="user-a", limit=10)

    assert [memory.content for memory in results] == [
        "用户非常喜欢猫",
        "用户喜欢猫",
    ]


def test_sqlite_repository_deletes_memory(tmp_path: Path) -> None:
    repository = SQLiteMemoryRepository(tmp_path / "memory.db")
    memory = make_memory("可删除")
    repository.save(memory)

    assert repository.delete(memory.id) is True
    assert repository.get(memory.id) is None
    assert repository.delete(memory.id) is False


def test_sqlite_repository_migrates_legacy_memories_idempotently(
    tmp_path: Path,
) -> None:
    path = tmp_path / "memory.db"
    legacy_service = LegacyMemoryService(SQLiteMemoryStore(path))
    legacy = legacy_service.create_memory(
        user_id="user-a",
        key="preference",
        value="用户喜欢简洁回答",
        category="preference",
    )

    first = SQLiteMemoryRepository(path)
    second = SQLiteMemoryRepository(path)

    restored = second.get(legacy.memory_id)
    assert restored is not None
    assert restored.type is MemoryType.PREFERENCE
    assert restored.content == "用户喜欢简洁回答"
    assert restored.metadata["user_id"] == "user-a"
    assert restored.metadata["key"] == "preference"
    assert len(first.search("简洁", user_id="user-a")) == 1

    assert second.delete(legacy.memory_id) is True
    third = SQLiteMemoryRepository(path)
    assert third.get(legacy.memory_id) is None


def test_memory_service_creates_searches_and_deletes(tmp_path: Path) -> None:
    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    memory = service.create_memory(
        type=MemoryType.PREFERENCE,
        content="用户喜欢简洁回答",
        importance=0.8,
        metadata={"source": "explicit"},
        user_id="user-a",
    )

    assert service.get_memory(memory.id) == memory
    assert service.search_memories("简洁", user_id="user-a") == [memory]
    assert service.search_memories("简洁", user_id="user-b") == []
    assert service.delete_memory(memory.id) is True


@pytest.mark.anyio
async def test_agent_provider_formats_retrieved_memory(tmp_path: Path) -> None:
    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    service.create_memory(
        type=MemoryType.PREFERENCE,
        content="用户喜欢简洁回答",
        importance=0.8,
        user_id="user-a",
    )
    provider = AgentMemoryProvider(service)

    assert await provider.retrieve("user-a", "简洁") == [
        "[preference] 用户喜欢简洁回答"
    ]


class RecordingLLM:
    def __init__(self) -> None:
        self.prompt = ""

    async def generate(self, prompt: str) -> str:
        self.prompt = prompt
        return "reply"


class RecordingOutput:
    async def send(self, message: str) -> None:
        assert message == "reply"


@pytest.mark.anyio
async def test_memory_is_retrieved_before_agent_prompt(tmp_path: Path) -> None:
    service = MemoryService(SQLiteMemoryRepository(tmp_path / "memory.db"))
    service.create_memory(
        type=MemoryType.INSTRUCTION,
        content="回答保持简洁",
        importance=1,
        user_id="user-a",
    )
    llm = RecordingLLM()
    orchestrator = ConversationOrchestrator(
        memory=AgentMemoryProvider(service),
        llm=llm,
        output=RecordingOutput(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="user-a", message="请简洁说明")
    )

    assert result == "reply"
    assert "[instruction] 回答保持简洁" in llm.prompt


@pytest.mark.anyio
async def test_runtime_builder_uses_persistent_memory_system(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = tmp_path / "runtime-memory.db"
    monkeypatch.setenv("MEMORY_DATABASE_PATH", str(path))
    first = build_runtime()

    first.orchestrator.memory.service.create_memory(
        type=MemoryType.FACT,
        content="用户喜欢猫",
        importance=0.7,
        user_id="user-a",
    )

    second = build_runtime()
    assert isinstance(second.orchestrator.memory, AgentMemoryProvider)
    assert await second.orchestrator.memory.retrieve("user-a", "喜欢猫") == [
        "[fact] 用户喜欢猫"
    ]
