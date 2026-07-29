from dataclasses import FrozenInstanceError

import pytest

from app.core.memory import MemoryCandidate


@pytest.mark.parametrize(
    ("category", "key"),
    [
        ("profile", "name"),
        ("preference", "preference"),
        ("interest", "interest"),
    ],
)
def test_memory_candidate_accepts_supported_categories(
    category,
    key,
):
    candidate = MemoryCandidate(
        key=key,
        value="value",
        category=category,
    )

    assert candidate.key == key
    assert candidate.value == "value"
    assert candidate.category == category


def test_memory_candidate_is_keyword_only_and_frozen():
    with pytest.raises(TypeError):
        MemoryCandidate("name", "Nova", "profile")

    candidate = MemoryCandidate(
        key="name",
        value="Nova",
        category="profile",
    )
    with pytest.raises(FrozenInstanceError):
        candidate.value = "Other"


@pytest.mark.parametrize("field", ["key", "value"])
@pytest.mark.parametrize("invalid", ["", "   "])
def test_memory_candidate_rejects_blank_fields(
    field,
    invalid,
):
    values = {
        "key": "name",
        "value": "Nova",
        "category": "profile",
    }
    values[field] = invalid

    with pytest.raises(
        ValueError,
        match=f"MemoryCandidate {field} must not be blank",
    ):
        MemoryCandidate(**values)


def test_memory_candidate_rejects_unsupported_category():
    with pytest.raises(
        ValueError,
        match="Unsupported memory category: emotion",
    ):
        MemoryCandidate(
            key="mood",
            value="calm",
            category="emotion",
        )
