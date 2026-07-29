import asyncio

import pytest

from app.core.companion import CompanionProfile
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    get_companion_execution_context,
    reset_companion_execution_context,
)


def make_profile(name: str) -> CompanionProfile:
    return CompanionProfile(
        name=name,
        personality=f"{name} personality",
        speaking_style=f"{name} style",
    )


def test_context_defaults_to_none_and_token_reset():
    assert get_companion_execution_context() is None
    context = CompanionExecutionContext(
        profile=make_profile("Nova")
    )

    token = bind_companion_execution_context(context)
    assert get_companion_execution_context() is context
    reset_companion_execution_context(token)

    assert get_companion_execution_context() is None


def test_context_reset_restores_nested_value():
    outer = CompanionExecutionContext(
        profile=make_profile("Outer")
    )
    inner = CompanionExecutionContext(
        profile=make_profile("Inner")
    )
    outer_token = bind_companion_execution_context(outer)
    try:
        inner_token = bind_companion_execution_context(inner)
        assert get_companion_execution_context() is inner
        reset_companion_execution_context(inner_token)
        assert get_companion_execution_context() is outer
    finally:
        reset_companion_execution_context(outer_token)


@pytest.mark.anyio
async def test_context_isolates_concurrent_async_tasks():
    first = CompanionExecutionContext(
        profile=make_profile("First")
    )
    second = CompanionExecutionContext(
        profile=make_profile("Second")
    )
    ready = asyncio.Event()
    observations: dict[str, str] = {}

    async def worker(
        name: str,
        context: CompanionExecutionContext,
    ) -> None:
        token = bind_companion_execution_context(context)
        try:
            if name == "first":
                ready.set()
                await asyncio.sleep(0)
            else:
                await ready.wait()
            current = get_companion_execution_context()
            assert current is not None
            observations[name] = current.profile.name
        finally:
            reset_companion_execution_context(token)

    await asyncio.gather(
        worker("first", first),
        worker("second", second),
    )

    assert observations == {
        "first": "First",
        "second": "Second",
    }
    assert get_companion_execution_context() is None
