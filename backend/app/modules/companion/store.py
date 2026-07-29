from typing import Protocol

from app.core.companion import CompanionProfile


class CompanionStore(Protocol):
    """Persistence contract for CompanionProfile snapshots."""

    def save(self, profile: CompanionProfile) -> None: ...

    def get(
        self,
        companion_id: str,
    ) -> CompanionProfile | None: ...

    def get_default(self) -> CompanionProfile | None: ...

    def update(self, profile: CompanionProfile) -> None: ...
