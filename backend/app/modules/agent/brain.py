from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.agent.models import AgentDecision
from app.core.orchestrator.decision_parser import parse_agent_decision
from app.modules.llm.service import LLMService


class AgentBrain:
    def __init__(
        self,
        llm_service: LLMService,
    ):
        self.llm_service = llm_service

    async def reason(
        self,
        context: AgentContext,
    ) -> AgentDecision:
        prompt = build_prompt_context(context)
        response = await self.llm_service.generate(prompt)
        return parse_agent_decision(response.content)
