from uuid import UUID

import pytest

from app.core.knowledge import KnowledgeDocument
from app.modules.knowledge.simple_chunker import SimpleChunker


def make_document(content: str) -> KnowledgeDocument:
    return KnowledgeDocument(
        title="Companion Guide",
        content=content,
    )


def test_simple_chunker_splits_by_python_characters():
    chunks = SimpleChunker(chunk_size=4).chunk(
        make_document("abcdefghij")
    )

    assert [chunk.content for chunk in chunks] == [
        "abcd",
        "efgh",
        "ij",
    ]


def test_simple_chunker_supports_overlap():
    chunks = SimpleChunker(
        chunk_size=4,
        overlap=2,
    ).chunk(make_document("abcdef"))

    assert [chunk.content for chunk in chunks] == [
        "abcd",
        "cdef",
    ]


def test_simple_chunker_returns_new_empty_list_for_empty_text():
    chunker = SimpleChunker(chunk_size=4)

    first = chunker.chunk(make_document(""))
    second = chunker.chunk(make_document(""))

    assert first == []
    assert second == []
    assert first is not second


def test_simple_chunker_preserves_whitespace_exactly():
    chunks = SimpleChunker(chunk_size=3).chunk(
        make_document(" a \nb ")
    )

    assert "".join(chunk.content for chunk in chunks) == (
        " a \nb "
    )


def test_simple_chunker_inherits_title_and_creates_fresh_ids():
    chunker = SimpleChunker(chunk_size=2)

    first = chunker.chunk(make_document("abcd"))
    second = chunker.chunk(make_document("abcd"))

    assert {
        chunk.source
        for chunk in first
    } == {"Companion Guide"}
    assert len({chunk.chunk_id for chunk in first}) == 2
    assert first[0].chunk_id != second[0].chunk_id
    assert all(
        UUID(chunk.chunk_id).version == 4
        for chunk in first
    )


@pytest.mark.parametrize(
    ("chunk_size", "overlap"),
    [
        (0, 0),
        (-1, 0),
        (4, -1),
        (4, 4),
        (4, 5),
    ],
)
def test_simple_chunker_rejects_invalid_parameters(
    chunk_size,
    overlap,
):
    with pytest.raises(ValueError):
        SimpleChunker(
            chunk_size=chunk_size,
            overlap=overlap,
        )
