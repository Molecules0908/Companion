from app.core.agent.loop import AgentLoop
from app.core.agent.state import AgentState


class AgentController:
    """Entry point for one agent run."""

    def __init__(
        self,
        agent_loop: AgentLoop,
    ) -> None:
        self.agent_loop = agent_loop

    async def run(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: str,
    ) -> str:
        state = AgentState(
            user_id=user_id,
            user_message=message,
            conversation_id=conversation_id,
        )

        await self.agent_loop.run(state)

        if state.final_response is None:
            raise RuntimeError(
                "Agent loop completed without a final response"
            )

        return state.final_response
