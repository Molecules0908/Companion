from app.core.agent.context import AgentContext
from app.core.avatar import AvatarState


class RuleBasedAvatarController:
    """Map explicit current-user emotion to Avatar intent."""

    def decide(
        self,
        context: AgentContext,
    ) -> AvatarState:
        emotion = (
            context.emotion_state.emotion
            if context.emotion_state is not None
            else None
        )
        if emotion == "happy":
            return AvatarState(
                status="idle",
                expression="happy",
                action="wave",
            )
        if emotion in {"tired", "anxious"}:
            return AvatarState(
                status="idle",
                expression="concerned",
                action="nod",
            )
        return AvatarState.default()
