from typing import Protocol

from app.core.vision import FaceIdentity


class FaceIdentityStore(Protocol):
    """Persistence contract for FaceIdentity snapshots."""

    def save(self, identity: FaceIdentity) -> None: ...

    def get(
        self,
        identity_id: str,
    ) -> FaceIdentity | None: ...

    def list_identities(self) -> list[FaceIdentity]: ...

    def list_by_user(
        self,
        user_id: str,
    ) -> list[FaceIdentity]: ...
