from app.modules.relationship.models import RelationshipState
from app.modules.relationship.repository import RelationshipRepository


class RelationshipProvider:
    """Read-only Runtime access to persisted relationship state."""

    def __init__(self, repository: RelationshipRepository) -> None:
        self._repository = repository

    def get_relationship(self, user_id: str) -> RelationshipState | None:
        return self._repository.get(user_id)
