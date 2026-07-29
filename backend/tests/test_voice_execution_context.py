import asyncio
from dataclasses import FrozenInstanceError

import pytest

from app.core.voice.execution_context import (
    VoiceExecutionContext,
    bind_voice_execution_context,
    get_voice_execution_context,
    reset_voice_execution_context,
)


def test_voice_execution_context_defaults_to_none():
    assert get_voice_execution_context() is None


def test_voice_execution_context_is_frozen():
    context = VoiceExecutionContext(input_id="input", output_id="output")

    with pytest.raises(FrozenInstanceError):
        context.input_id = "changed"  # type: ignore[misc]


def test_voice_execution_context_bind_and_reset():
    context = VoiceExecutionContext(input_id="input", output_id="output")

    token = bind_voice_execution_context(context)
    try:
        assert get_voice_execution_context() is context
    finally:
        reset_voice_execution_context(token)

    assert get_voice_execution_context() is None


def test_voice_execution_context_nested_reset_restores_previous_value():
    outer = VoiceExecutionContext(input_id="outer")
    inner = VoiceExecutionContext(input_id="inner")

    outer_token = bind_voice_execution_context(outer)
    try:
        inner_token = bind_voice_execution_context(inner)
        try:
            assert get_voice_execution_context() is inner
        finally:
            reset_voice_execution_context(inner_token)

        assert get_voice_execution_context() is outer
    finally:
        reset_voice_execution_context(outer_token)

    assert get_voice_execution_context() is None


def test_voice_execution_context_isolates_concurrent_requests():
    async def exercise_contexts():
        ready = asyncio.Event()
        observed: dict[str, VoiceExecutionContext | None] = {}

        async def run_request(name: str):
            context = VoiceExecutionContext(
                input_id=f"{name}-input",
                output_id=f"{name}-output",
            )
            token = bind_voice_execution_context(context)
            try:
                if name == "a":
                    ready.set()
                    await asyncio.sleep(0)
                else:
                    await ready.wait()
                observed[name] = get_voice_execution_context()
            finally:
                reset_voice_execution_context(token)

        await asyncio.gather(run_request("a"), run_request("b"))
        return observed

    observed = asyncio.run(exercise_contexts())

    assert observed["a"] == VoiceExecutionContext(
        input_id="a-input",
        output_id="a-output",
    )
    assert observed["b"] == VoiceExecutionContext(
        input_id="b-input",
        output_id="b-output",
    )
    assert get_voice_execution_context() is None
