from dataclasses import dataclass, field
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


@dataclass(frozen=True, kw_only=True)
class KnowledgeDocument:
    title: str
    content: str
    document_id: str = field(default_factory=_new_id)


@dataclass(frozen=True, kw_only=True)
class KnowledgeChunk:
    content: str
    source: str
    chunk_id: str = field(default_factory=_new_id)
