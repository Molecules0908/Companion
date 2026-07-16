from dataclasses import dataclass, field


@dataclass
class ConversationContext:
    """
    Runtime context for a single conversation turn.

    This object only stores temporary state.
    It does not persist data.
    """

    user_id: str

    message: str

    memories: list[str] = field(default_factory=list)

    metadata: dict[str, str] = field(default_factory=dict)