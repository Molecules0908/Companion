import asyncio
from dataclasses import FrozenInstanceError

import pytest

from app.core.avatar import (
    AvatarLifecycleContext,
    AvatarLifecycleState,
    bind_avatar_lifecycle_context,
    get_avatar_lifecycle_context,
    reset_avatar_lifecycle_context,
    transition_avatar_lifecycle,
)


def _states(context):
    return tuple(event.state for event in context.events)


def test_lifecycle_context_uses_immutable_snapshots_and_reset():
    initial = AvatarLifecycleContext(
        current_state=AvatarLifecycleState.IDLE,
    )
    token = bind_avatar_lifecycle_context(initial)
    try:
        transition_avatar_lifecycle(
            AvatarLifecycleState.LISTENING
        )
        first = get_avatar_lifecycle_context()
        transition_avatar_lifecycle(
            AvatarLifecycleState.THINKING
        )
        second = get_avatar_lifecycle_context()

        assert initial.events == ()
        assert first is not initial
        assert second is not first
        assert _states(first) == (
            AvatarLifecycleState.LISTENING,
        )
        assert _states(second) == (
            AvatarLifecycleState.LISTENING,
            AvatarLifecycleState.THINKING,
        )
        with pytest.raises(FrozenInstanceError):
            second.current_state = AvatarLifecycleState.IDLE
    finally:
        reset_avatar_lifecycle_context(token)

    assert get_avatar_lifecycle_context() is None


def test_transition_without_bound_context_is_no_op():
    transition_avatar_lifecycle(
        AvatarLifecycleState.LISTENING
    )

    assert get_avatar_lifecycle_context() is None


@pytest.mark.anyio
async def test_lifecycle_context_isolates_concurrent_requests():
    barrier = asyncio.Event()

    async def run(states):
        token = bind_avatar_lifecycle_context(
            AvatarLifecycleContext(
                current_state=AvatarLifecycleState.IDLE,
            )
        )
        try:
            transition_avatar_lifecycle(states[0])
            await barrier.wait()
            transition_avatar_lifecycle(states[1])
            return _states(get_avatar_lifecycle_context())
        finally:
            reset_avatar_lifecycle_context(token)

    first = asyncio.create_task(
        run(
            (
                AvatarLifecycleState.LISTENING,
                AvatarLifecycleState.THINKING,
            )
        )
    )
    second = asyncio.create_task(
        run(
            (
                AvatarLifecycleState.SPEAKING,
                AvatarLifecycleState.IDLE,
            )
        )
    )
    await asyncio.sleep(0)
    barrier.set()

    assert await asyncio.gather(first, second) == [
        (
            AvatarLifecycleState.LISTENING,
            AvatarLifecycleState.THINKING,
        ),
        (
            AvatarLifecycleState.SPEAKING,
            AvatarLifecycleState.IDLE,
        ),
    ]
    assert get_avatar_lifecycle_context() is None
