from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

from app.core.avatar.models import AvatarState

if TYPE_CHECKING:
    from app.core.agent.context import AgentContext


@runtime_checkable
class AvatarController(Protocol):
    def decide(
        self,
        context: AgentContext,
    ) -> AvatarState:
        ...
