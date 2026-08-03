from dataclasses import FrozenInstanceError
from datetime import UTC
from types import MappingProxyType
from uuid import UUID

import pytest

from app.memory.exceptions import (
    InvalidMemoryContentError,
    InvalidMemoryImportanceError,
    InvalidMemoryMetadataError,
    InvalidMemoryTypeError,
)
from app.memory.models import Memory
from app.memory.types import MemoryType


def test_memory_type_has_the_foundation_values() -> None:
    assert {memory_type.value for memory_type in MemoryType} == {
        "preference",
        "fact",
        "experience",
        "relationship",
        "instruction",
        "identity",
        "goal",
        "habit",
    }


def test_memory_creation_uses_uuid_utc_and_immutable_metadata() -> None:
    source_metadata = {
        "source": "conversation",
        "context": {"topic": "pets"},
        "tags": ["explicit", "profile"],
    }

    memory = Memory(
        type=MemoryType.PREFERENCE,
        content="用户喜欢猫",
        importance=0.8,
        metadata=source_metadata,
    )

    assert UUID(memory.id).version == 4
    assert memory.type is MemoryType.PREFERENCE
    assert memory.content == "用户喜欢猫"
    assert memory.importance == 0.8
    assert memory.created_at.tzinfo is UTC
    assert memory.updated_at.tzinfo is UTC
    assert isinstance(memory.metadata, MappingProxyType)
    assert isinstance(memory.metadata["context"], MappingProxyType)
    assert memory.metadata["tags"] == ("explicit", "profile")

    source_metadata["context"]["topic"] = "changed"
    source_metadata["tags"].append("changed")
    assert memory.metadata["context"]["topic"] == "pets"
    assert memory.metadata["tags"] == ("explicit", "profile")


def test_memory_is_frozen_and_keyword_only() -> None:
    memory = Memory(
        type=MemoryType.FACT,
        content="用户住在上海",
        importance=0.5,
    )

    with pytest.raises(FrozenInstanceError):
        memory.content = "changed"
    with pytest.raises(TypeError):
        Memory(MemoryType.FACT, "content", 0.5)
    with pytest.raises(TypeError):
        memory.metadata["source"] = "manual"


@pytest.mark.parametrize("importance", [-0.01, 1.01, True, "0.5"])
def test_memory_rejects_invalid_importance(importance: object) -> None:
    with pytest.raises(InvalidMemoryImportanceError):
        Memory(
            type=MemoryType.FACT,
            content="valid",
            importance=importance,  # type: ignore[arg-type]
        )


def test_memory_accepts_importance_boundaries() -> None:
    assert Memory(
        type=MemoryType.FACT,
        content="minimum",
        importance=0,
    ).importance == 0.0
    assert Memory(
        type=MemoryType.FACT,
        content="maximum",
        importance=1,
    ).importance == 1.0


@pytest.mark.parametrize("content", ["", "   "])
def test_memory_rejects_empty_content(content: str) -> None:
    with pytest.raises(InvalidMemoryContentError):
        Memory(
            type=MemoryType.FACT,
            content=content,
            importance=0.5,
        )


def test_memory_rejects_non_enum_type() -> None:
    with pytest.raises(InvalidMemoryTypeError):
        Memory(
            type="fact",  # type: ignore[arg-type]
            content="valid",
            importance=0.5,
        )


@pytest.mark.parametrize(
    "metadata",
    [
        ["not", "a", "mapping"],
        {1: "non-string key"},
        {"unsupported": object()},
    ],
)
def test_memory_rejects_invalid_metadata(metadata: object) -> None:
    with pytest.raises(InvalidMemoryMetadataError):
        Memory(
            type=MemoryType.FACT,
            content="valid",
            importance=0.5,
            metadata=metadata,  # type: ignore[arg-type]
        )
