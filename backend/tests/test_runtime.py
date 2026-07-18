import pytest

from app.core.runtime.builder import build_runtime


@pytest.mark.anyio
async def test_runtime_chat():

    runtime = build_runtime()

    result = await runtime.chat(
        user_id="001",
        message="hello",
    )

    assert result == "mock response"