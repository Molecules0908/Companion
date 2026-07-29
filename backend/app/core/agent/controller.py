from app.core.agent.loop import AgentLoop
from app.core.agent.state import AgentState
from app.core.emotion import EmotionState
from app.core.tools.execution_context import (
    ToolExecutionContext,
    bind_tool_execution_context,
    reset_tool_execution_context,
)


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
        current_message_id: str | None = None,
        emotion_state: EmotionState | None = None,
    ) -> str:
        state = AgentState(
            user_id=user_id,
            user_message=message,
            conversation_id=conversation_id,
            current_message_id=current_message_id,
            emotion_state=emotion_state,
        )

        context_token = bind_tool_execution_context(
            ToolExecutionContext(
                user_id=state.user_id,
            )
        )
        try:
            await self.agent_loop.run(state)
        finally:
            reset_tool_execution_context(
                context_token
            )

        if state.final_response is None:
            raise RuntimeError(
                "Agent loop completed without a final response"
            )

        return state.final_response
