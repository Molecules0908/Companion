import json

import pytest

from app.core.agent import AgentController, AgentLoop, AgentState
from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry
from app.plugins.tools.calculator import CalculatorTool


class EmptyMemory(MemoryProvider):
    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        return []


class NullOutput(OutputAdapter):
    async def send(
        self,
        content: str,
    ) -> None:
        pass


class SequenceLLM(LLMProvider):
    def __init__(self) -> None:
        self.responses = [
            json.dumps(
                {
                    "tool_name": "calculator",
                    "arguments": {
                        "expression": "123*456",
                    },
                }
            ),
            "56088",
        ]
        self.prompts: list[str] = []

    async def generate(
        self,
        prompt: str,
    ) -> str:
        self.prompts.append(prompt)
        return self.responses.pop(0)


class RecordingReasoner:
    def __init__(
        self,
        orchestrator: ConversationOrchestrator,
    ) -> None:
        self.orchestrator = orchestrator
        self.states: list[AgentState] = []

    async def reason(self, state: AgentState):
        self.states.append(state)
        return await self.orchestrator.reason(state)


@pytest.mark.anyio
async def test_agent_executes_calculator_and_observes_result():
    registry = ToolRegistry()
    registry.register(CalculatorTool())
    llm = SequenceLLM()
    orchestrator = ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=llm,
        output=NullOutput(),
        tool_definitions=registry.list_definitions,
    )
    reasoner = RecordingReasoner(orchestrator)
    provider = ExecutorToolProvider(
        ToolExecutor(registry)
    )
    controller = AgentController(
        AgentLoop(reasoner, provider)
    )

    result = await controller.run(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Calculate 123*456",
    )

    assert result == "56088"
    assert len(reasoner.states) == 2
    final_state = reasoner.states[-1]
    assert len(final_state.tool_calls) == 1
    tool_call = final_state.tool_calls[0]
    assert tool_call.tool_name == "calculator"
    assert tool_call.arguments == {
        "expression": "123*456"
    }
    assert tool_call.call_id
    assert len(final_state.tool_results) == 1
    tool_result = final_state.tool_results[0]
    assert tool_result.call_id == tool_call.call_id
    assert tool_result.result == "56088"
    assert tool_result.error is None
    assert '"name": "calculator"' in llm.prompts[0]
    assert "result=56088" in llm.prompts[1]
