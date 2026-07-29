from app.core.agent.context import AgentContext
from app.core.avatar import AvatarState


class MockAvatarController:
    def __init__(
        self,
        state: AvatarState,
        *,
        error: Exception | None = None,
    ) -> None:
        self.state = state
        self.error = error
        self.contexts: list[AgentContext] = []

    def decide(
        self,
        context: AgentContext,
    ) -> AvatarState:
        self.contexts.append(context)
        if self.error is not None:
            raise self.error
        return self.state
