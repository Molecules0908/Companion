from typing import Protocol

from app.core.agent.models import (
    AgentDecision,
    FinalAnswer,
    ToolCall,
    ToolResult,
)
from app.core.agent.state import AgentState
from app.core.contracts.tool import ToolProvider


class AgentReasoner(Protocol):
    """Capability required by AgentLoop for reasoning."""

    async def reason(
        self,
        state: AgentState,
    ) -> AgentDecision:
        """Return the next decision for an agent run."""


class AgentLoopLimitExceeded(RuntimeError):
    """Raised when an agent run cannot finish in time."""


class AgentLoop:
    """Control a Reason, Action, Observation loop."""

    def __init__(
        self,
        orchestrator: AgentReasoner,
        tool_provider: ToolProvider,
        max_steps: int = 5,
    ) -> None:
        self.orchestrator = orchestrator
        self.tool_provider = tool_provider
        self.max_steps = max_steps

    async def run(
        self,
        state: AgentState,
    ) -> FinalAnswer:
        while state.current_step < self.max_steps:
            state.current_step += 1
            decision = await self.orchestrator.reason(
                state
            )

            if isinstance(decision, FinalAnswer):
                state.final_response = decision.response
                return decision

            await self._execute_tool(
                state,
                decision,
            )

        raise AgentLoopLimitExceeded(
            "Agent loop exceeded max steps: "
            f"{self.max_steps}"
        )

    async def _execute_tool(
        self,
        state: AgentState,
        tool_call: ToolCall,
    ) -> None:
        state.tool_calls.append(tool_call)

        try:
            result = await self.tool_provider.execute(
                tool_call.tool_name,
                tool_call.arguments,
            )
        except Exception as error:
            tool_result = ToolResult(
                call_id=tool_call.call_id,
                tool_name=tool_call.tool_name,
                error=self._format_tool_error(error),
            )
        else:
            tool_result = ToolResult(
                call_id=tool_call.call_id,
                tool_name=tool_call.tool_name,
                result=result,
            )

        state.tool_results.append(tool_result)

    def _format_tool_error(
        self,
        error: Exception,
    ) -> str:
        if (
            isinstance(error, KeyError)
            and error.args
            and isinstance(error.args[0], str)
            and error.args[0].startswith("Tool not found: ")
        ):
            return error.args[0]

        return f"{type(error).__name__}: {error}"
