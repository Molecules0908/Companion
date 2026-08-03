from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime

from app.modules.relationship.models import RelationshipState
from app.modules.relationship.policy import (
    DefaultRelationshipUpdatePolicy,
    RelationshipUpdatePolicy,
)
from app.modules.relationship.repository import RelationshipRepository


class RelationshipService:
    """Business operations for persistent relationship state."""

    def __init__(
        self,
        repository: RelationshipRepository,
        *,
        policy: RelationshipUpdatePolicy | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.policy = policy or DefaultRelationshipUpdatePolicy()
        self.clock = clock or (lambda: datetime.now(UTC))

    def get_relationship(self, user_id: str) -> RelationshipState | None:
        return self.repository.get(user_id)

    def get_or_create(self, user_id: str) -> RelationshipState:
        now = self.clock().astimezone(UTC)

        def transition(
            state: RelationshipState | None,
        ) -> RelationshipState:
            return state or RelationshipState(
                user_id=user_id,
                created_at=now,
                updated_at=now,
            )

        return self.repository.mutate(user_id, transition)

    def record_interaction(self, user_id: str) -> RelationshipState:
        now = self.clock().astimezone(UTC)

        def transition(
            state: RelationshipState | None,
        ) -> RelationshipState:
            current = state or RelationshipState(
                user_id=user_id,
                created_at=now,
                updated_at=now,
            )
            return self.policy.apply(current, now)

        return self.repository.mutate(user_id, transition)

    def update_strengths(
        self,
        user_id: str,
        *,
        trust: float | None = None,
        affection: float | None = None,
    ) -> RelationshipState:
        now = self.clock().astimezone(UTC)

        def transition(
            state: RelationshipState | None,
        ) -> RelationshipState:
            current = state or RelationshipState(
                user_id=user_id,
                created_at=now,
                updated_at=now,
            )
            return replace(
                current,
                trust=current.trust if trust is None else trust,
                affection=(
                    current.affection if affection is None else affection
                ),
                updated_at=now,
            )

        return self.repository.mutate(user_id, transition)
