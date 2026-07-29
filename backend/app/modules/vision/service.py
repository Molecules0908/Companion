from app.core.vision import FaceIdentity, IdentityMatch
from app.core.vision.models import validate_confidence
from app.core.vision.provider import VisionProvider
from app.modules.vision.store import FaceIdentityStore


class FaceRecognitionService:
    """Register and match face identities through a Provider."""

    def __init__(
        self,
        store: FaceIdentityStore,
        provider: VisionProvider,
        threshold: float = 0.8,
    ) -> None:
        validate_confidence(threshold)
        self.store = store
        self.provider = provider
        self.threshold = threshold

    def register_face(
        self,
        user_id: str,
        image: bytes,
    ) -> FaceIdentity:
        identity = FaceIdentity(
            user_id=user_id,
            embedding=self.provider.extract_embedding(image),
        )
        self.store.save(identity)
        return identity

    def identify(self, image: bytes) -> IdentityMatch:
        embedding = self.provider.extract_embedding(image)
        identities = self.store.list_identities()
        if not identities:
            return IdentityMatch(
                identity_id=None,
                user_id=None,
                confidence=0.0,
            )

        best_identity: FaceIdentity | None = None
        best_confidence = -1.0
        for identity in identities:
            confidence = self.provider.compare(
                embedding,
                identity.embedding,
            )
            validate_confidence(confidence)
            if confidence > best_confidence:
                best_identity = identity
                best_confidence = confidence

        assert best_identity is not None
        matched = best_confidence >= self.threshold
        return IdentityMatch(
            identity_id=(
                best_identity.identity_id
                if matched
                else None
            ),
            user_id=(
                best_identity.user_id
                if matched
                else None
            ),
            confidence=best_confidence,
        )
