from app.modules.emotion.state import EmotionState
from app.modules.emotion.service import EmotionService


class EmotionProvider:
    """
    Adapter between emotion system
    and conversation runtime.
    """

    def __init__(
        self,
        service: EmotionService,
    ):
        self.service = service

    def get_state(
        self,
    ) -> EmotionState:
        """
        Retrieve current emotion state.
        """

        return self.service.get_state()