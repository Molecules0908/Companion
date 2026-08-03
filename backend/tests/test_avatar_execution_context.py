import asyncio

import pytest

from app.core.avatar import AvatarState
from app.core.avatar.execution_context import (
    AvatarExecutionContext,
    bind_avatar_execution_context,
    get_avatar_execution_context,
    reset_avatar_execution_context,
    update_avatar_execution_state,
    set_avatar_candidate,
)


def context(expression: str) -> AvatarExecutionContext:
    return AvatarExecutionContext(
        avatar_state=AvatarState(
            status="idle",
            expression=expression,
            action="none",
        )
    )


def test_avatar_execution_context_defaults_to_none():
    assert get_avatar_execution_context() is None


def test_avatar_execution_context_binds_updates_and_resets():
    token = bind_avatar_execution_context(
        context("neutral")
    )
    try:
        update_avatar_execution_state(
            AvatarState(
                status="idle",
                expression="happy",
                action="wave",
            )
        )
        current = get_avatar_execution_context()
        assert current is not None
        assert current.avatar_state.expression == "happy"
    finally:
        reset_avatar_execution_context(token)

    assert get_avatar_execution_context() is None


def test_avatar_execution_context_restores_nested_value():
    outer = context("neutral")
    outer_token = bind_avatar_execution_context(outer)
    try:
        inner_token = bind_avatar_execution_context(
            context("concerned")
        )
        try:
            assert (
                get_avatar_execution_context()
                .avatar_state.expression
                == "concerned"
            )
        finally:
            reset_avatar_execution_context(inner_token)
        assert get_avatar_execution_context() is outer
    finally:
        reset_avatar_execution_context(outer_token)


def test_update_without_bound_context_does_not_create_state():
    update_avatar_execution_state(
        AvatarState(
            status="idle",
            expression="happy",
            action="wave",
        )
    )

    assert get_avatar_execution_context() is None


def test_formal_candidate_has_priority_over_legacy_controller_state():
    initial = context("neutral")
    token = bind_avatar_execution_context(initial)
    candidate = AvatarState(
        status="idle",
        expression="happy",
        action="celebrating",
        avatar_id="default",
    )
    try:
        set_avatar_candidate(
            candidate,
            baseline_updated_at=initial.avatar_state.updated_at,
        )
        update_avatar_execution_state(
            AvatarState(
                status="idle",
                expression="concerned",
                action="nod",
            )
        )
        current = get_avatar_execution_context()
        assert current.candidate_state is candidate
        assert current.effective_state is candidate
        assert current.avatar_state.expression == "concerned"
    finally:
        reset_avatar_execution_context(token)


def test_legacy_controller_update_preserves_request_avatar_id():
    initial = AvatarExecutionContext(
        avatar_state=AvatarState.default(avatar_id="avatar-a"),
        avatar_id="avatar-a",
    )
    token = bind_avatar_execution_context(initial)
    try:
        update_avatar_execution_state(
            AvatarState(
                status="idle",
                expression="happy",
                action="wave",
            )
        )
        assert get_avatar_execution_context().effective_state.avatar_id == (
            "avatar-a"
        )
    finally:
        reset_avatar_execution_context(token)


@pytest.mark.anyio
async def test_avatar_execution_context_isolates_async_tasks():
    ready = asyncio.Event()
    seen: dict[str, str] = {}

    async def worker(name: str, expression: str):
        token = bind_avatar_execution_context(
            context(expression)
        )
        try:
            if name == "first":
                ready.set()
                await asyncio.sleep(0)
            else:
                await ready.wait()
            seen[name] = (
                get_avatar_execution_context()
                .avatar_state.expression
            )
        finally:
            reset_avatar_execution_context(token)

    await asyncio.gather(
        worker("first", "happy"),
        worker("second", "concerned"),
    )

    assert seen == {
        "first": "happy",
        "second": "concerned",
    }
    assert get_avatar_execution_context() is None
