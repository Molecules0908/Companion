from app.modules.emotion.state import EmotionState


class EmotionService:
    """
    Manage current emotional state.
    """

    def __init__(
        self,
        state: EmotionState,
    ):
        self.state = state

    def get_state(
        self,
    ) -> EmotionState:
        """
        Get current emotion state.
        """

        return self.state

    def update_state(
        self,
        state: EmotionState,
    ) -> None:
        """
        Update current emotion state.
        """

        self.state = state