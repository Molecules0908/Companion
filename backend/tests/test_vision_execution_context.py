import asyncio

import pytest

from app.core.vision.execution_context import (
    VisionExecutionContext,
    bind_vision_execution_context,
    get_vision_execution_context,
    reset_vision_execution_context,
)


def test_vision_context_defaults_and_token_reset():
    assert get_vision_execution_context() is None
    context = VisionExecutionContext(
        user_id="user-a",
        confidence=0.9,
    )

    token = bind_vision_execution_context(context)
    assert get_vision_execution_context() is context
    reset_vision_execution_context(token)

    assert get_vision_execution_context() is None


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_vision_context_rejects_invalid_confidence(confidence):
    with pytest.raises(
        ValueError,
        match="^Vision confidence must be between "
        "0.0 and 1.0$",
    ):
        VisionExecutionContext(
            user_id="user-a",
            confidence=confidence,
        )


@pytest.mark.anyio
async def test_vision_context_isolates_concurrent_tasks():
    ready = asyncio.Event()
    observed: dict[str, str] = {}

    async def worker(name: str, confidence: float):
        token = bind_vision_execution_context(
            VisionExecutionContext(
                user_id=name,
                confidence=confidence,
            )
        )
        try:
            if name == "user-a":
                ready.set()
                await asyncio.sleep(0)
            else:
                await ready.wait()
            current = get_vision_execution_context()
            assert current is not None
            observed[name] = current.user_id
        finally:
            reset_vision_execution_context(token)

    await asyncio.gather(
        worker("user-a", 0.9),
        worker("user-b", 0.8),
    )

    assert observed == {
        "user-a": "user-a",
        "user-b": "user-b",
    }
    assert get_vision_execution_context() is None
