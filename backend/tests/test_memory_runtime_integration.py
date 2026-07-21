import pytest

from app.core.factory.llm_factory import LLMFactory
from app.core.runtime.builder import build_runtime
from app.modules.memory.sqlite_store import SQLiteMemoryStore


class RecordingLLM:
    def __init__(self, response: str) -> None:
        self.response = response
        self.prompts = []

    async def generate(
        self,
        prompt: str,
    ) -> str:
        self.prompts.append(prompt)
        return self.response


@pytest.mark.anyio
async def test_runtime_rebuild_recalls_previous_conversation(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "memory.db"
    first_llm = RecordingLLM("first response")
    second_llm = RecordingLLM("second response")
    providers = iter([first_llm, second_llm])
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        str(database_path),
    )
    monkeypatch.setattr(
        LLMFactory,
        "create",
        lambda settings, client: next(providers),
    )

    first_runtime = build_runtime()
    await first_runtime.chat(
        user_id="user-001",
        message="I like astronomy",
    )

    stored_records = SQLiteMemoryStore(
        database_path
    ).search(
        user_id="user-001",
        query="astronomy",
        limit=10,
    )
    assert len(stored_records) == 1
    assert stored_records[0].content == (
        "User: I like astronomy\n"
        "Assistant: first response"
    )

    second_runtime = build_runtime()
    await second_runtime.chat(
        user_id="user-001",
        message="astronomy",
    )

    assert stored_records[0].content in second_llm.prompts[0]
