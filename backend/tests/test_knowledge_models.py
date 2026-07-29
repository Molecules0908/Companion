from dataclasses import FrozenInstanceError, fields
from uuid import UUID

import pytest

from app.core.knowledge import (
    KnowledgeChunk,
    KnowledgeChunker,
    KnowledgeDocument,
    KnowledgeRetriever,
)


def test_knowledge_document_has_exact_fields_and_uuid():
    document = KnowledgeDocument(
        title="Guide",
        content="Content",
    )

    assert {field.name for field in fields(document)} == {
        "document_id",
        "title",
        "content",
    }
    assert UUID(document.document_id).version == 4


def test_knowledge_chunk_has_exact_fields_and_uuid():
    chunk = KnowledgeChunk(
        content="Content",
        source="Guide",
    )

    assert {field.name for field in fields(chunk)} == {
        "chunk_id",
        "content",
        "source",
    }
    assert UUID(chunk.chunk_id).version == 4


@pytest.mark.parametrize(
    ("model", "attribute"),
    [
        (
            KnowledgeDocument(
                title="Guide",
                content="Content",
            ),
            "title",
        ),
        (
            KnowledgeChunk(
                content="Content",
                source="Guide",
            ),
            "content",
        ),
    ],
)
def test_knowledge_models_are_frozen(model, attribute):
    with pytest.raises(FrozenInstanceError):
        setattr(model, attribute, "Changed")


def test_knowledge_models_are_keyword_only():
    with pytest.raises(TypeError):
        KnowledgeDocument("Guide", "Content")
    with pytest.raises(TypeError):
        KnowledgeChunk("Content", "Guide")


def test_knowledge_protocols_accept_conforming_objects():
    class FakeChunker:
        def chunk(self, document):
            return []

    class FakeRetriever:
        def retrieve(self, query, limit=5):
            return []

    assert isinstance(FakeChunker(), KnowledgeChunker)
    assert isinstance(FakeRetriever(), KnowledgeRetriever)
