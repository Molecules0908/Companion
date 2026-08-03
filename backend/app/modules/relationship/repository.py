from collections.abc import Callable
from typing import Protocol, runtime_checkable

from app.modules.relationship.models import RelationshipState


@runtime_checkable
class RelationshipRepository(Protocol):
    """Replaceable persistence contract for relationship state."""

    def get(self, user_id: str) -> RelationshipState | None: ...

    def save(self, state: RelationshipState) -> None: ...

    def update(self, state: RelationshipState) -> None: ...

    def mutate(
        self,
        user_id: str,
        transition: Callable[
            [RelationshipState | None],
            RelationshipState,
        ],
    ) -> RelationshipState: ...
