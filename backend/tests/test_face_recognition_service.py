import pytest

from app.core.vision import FaceIdentity
from app.modules.vision.service import FaceRecognitionService


class FakeIdentityStore:
    def __init__(self) -> None:
        self.identities: list[FaceIdentity] = []

    def save(self, identity: FaceIdentity) -> None:
        self.identities.append(identity)

    def get(self, identity_id: str):
        return next(
            (
                item
                for item in self.identities
                if item.identity_id == identity_id
            ),
            None,
        )

    def list_identities(self) -> list[FaceIdentity]:
        return list(self.identities)

    def list_by_user(
        self,
        user_id: str,
    ) -> list[FaceIdentity]:
        return [
            item
            for item in self.identities
            if item.user_id == user_id
        ]


class ProgrammableVisionProvider:
    def __init__(
        self,
        embedding: tuple[float, ...],
        scores: dict[tuple[float, ...], float],
    ) -> None:
        self.embedding = embedding
        self.scores = scores
        self.images: list[bytes] = []

    def extract_embedding(
        self,
        image: bytes,
    ) -> tuple[float, ...]:
        self.images.append(image)
        return self.embedding

    def compare(
        self,
        embedding1: tuple[float, ...],
        embedding2: tuple[float, ...],
    ) -> float:
        assert embedding1 == self.embedding
        return self.scores[embedding2]


def identity(
    identity_id: str,
    user_id: str,
    embedding: tuple[float, ...],
) -> FaceIdentity:
    return FaceIdentity(
        identity_id=identity_id,
        user_id=user_id,
        embedding=embedding,
    )


def test_register_face_extracts_and_saves_identity():
    store = FakeIdentityStore()
    provider = ProgrammableVisionProvider((0.1, 0.2), {})
    service = FaceRecognitionService(store, provider)

    registered = service.register_face(
        "user-a",
        b"image",
    )

    assert registered.user_id == "user-a"
    assert registered.embedding == (0.1, 0.2)
    assert store.identities == [registered]
    assert provider.images == [b"image"]


def test_identify_empty_store_returns_zero_confidence():
    service = FaceRecognitionService(
        FakeIdentityStore(),
        ProgrammableVisionProvider((0.1,), {}),
    )

    match = service.identify(b"image")

    assert match.identity_id is None
    assert match.user_id is None
    assert match.confidence == 0.0


def test_identify_selects_best_and_first_equal_score():
    store = FakeIdentityStore()
    first = identity("first", "user-a", (1.0,))
    equal = identity("equal", "user-b", (2.0,))
    lower = identity("lower", "user-c", (3.0,))
    store.identities = [first, equal, lower]
    provider = ProgrammableVisionProvider(
        (9.0,),
        {
            (1.0,): 0.9,
            (2.0,): 0.9,
            (3.0,): 0.7,
        },
    )

    match = FaceRecognitionService(
        store,
        provider,
        threshold=0.8,
    ).identify(b"image")

    assert match.identity_id == "first"
    assert match.user_id == "user-a"
    assert match.confidence == 0.9


def test_identify_threshold_is_inclusive_and_low_match_hides_id():
    store = FakeIdentityStore()
    stored = identity("identity-1", "user-a", (1.0,))
    store.identities = [stored]

    boundary = FaceRecognitionService(
        store,
        ProgrammableVisionProvider(
            (9.0,),
            {(1.0,): 0.8},
        ),
        threshold=0.8,
    ).identify(b"image")
    low = FaceRecognitionService(
        store,
        ProgrammableVisionProvider(
            (9.0,),
            {(1.0,): 0.79},
        ),
        threshold=0.8,
    ).identify(b"image")

    assert boundary.identity_id == "identity-1"
    assert boundary.user_id == "user-a"
    assert low.identity_id is None
    assert low.user_id is None
    assert low.confidence == 0.79


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_identify_rejects_invalid_provider_confidence(confidence):
    store = FakeIdentityStore()
    store.identities = [
        identity("identity-1", "user-a", (1.0,))
    ]
    service = FaceRecognitionService(
        store,
        ProgrammableVisionProvider(
            (9.0,),
            {(1.0,): confidence},
        ),
    )

    with pytest.raises(
        ValueError,
        match="^Vision confidence must be between "
        "0.0 and 1.0$",
    ):
        service.identify(b"image")


@pytest.mark.parametrize("threshold", [-0.1, 1.1])
def test_service_rejects_invalid_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="^Vision confidence must be between "
        "0.0 and 1.0$",
    ):
        FaceRecognitionService(
            FakeIdentityStore(),
            ProgrammableVisionProvider((), {}),
            threshold=threshold,
        )
