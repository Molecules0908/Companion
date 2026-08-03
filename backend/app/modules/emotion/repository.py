from collections.abc import Callable
from typing import Protocol, runtime_checkable

from app.modules.emotion.state import EmotionState


@runtime_checkable
class EmotionRepository(Protocol):
    def get(self, user_id: str) -> EmotionState | None: ...

    def save(self, state: EmotionState) -> None: ...

    def update(self, state: EmotionState) -> None: ...

    def mutate(
        self,
        user_id: str,
        transition: Callable[[EmotionState | None], EmotionState],
    ) -> EmotionState: ...
