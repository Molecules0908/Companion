from app.core.context.conversation_context import ConversationContext
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.llm import LLMProvider
from app.core.contracts.output import OutputAdapter
from app.modules.personality.provider import PersonalityProvider


class ConversationOrchestrator:
    """
    Central coordinator of conversation processing.

    The orchestrator coordinates capabilities,
    but does not implement them.
    """

    def __init__(
        self,
        memory: MemoryProvider,
        llm: LLMProvider,
        output: OutputAdapter,
        personality: PersonalityProvider | None = None,
    ):
        self.memory = memory
        self.llm = llm
        self.output = output
        self.personality = personality

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        """
        Process one conversation turn.
        """

        memories = await self.memory.retrieve(
            user_id=context.user_id,
            query=context.message,
        )

        context.memories = memories

        if self.personality:
            context.personality = (
                self.personality.get_profile()
            )

        prompt = self._build_prompt(
            context
        )

        response = await self.llm.generate(
            prompt
        )

        await self.output.send(
            response
        )

        return response

    def _build_prompt(
        self,
        context: ConversationContext,
    ) -> str:
        """
        Build temporary model prompt.

        No persistence or business logic here.
        """

        memory_text = "\n".join(
            context.memories
        )

        personality_text = ""

        if context.personality:
            personality_text = (
                f"Name: {context.personality.name}\n"
                f"Style: {context.personality.style}\n"
                f"Traits: "
                f"{', '.join(context.personality.traits)}"
            )

        return (
            f"Personality:\n"
            f"{personality_text}\n\n"
            f"User message:\n"
            f"{context.message}\n\n"
            f"Relevant memory:\n"
            f"{memory_text}"
        )