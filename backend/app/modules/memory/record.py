from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True, kw_only=True)
class MemoryRecord:
    """A structured long-term memory record."""

    memory_id: str = field(
        default_factory=lambda: str(uuid4())
    )
    user_id: str
    content: str
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    source: str
    conversation_id: str | None = None
