class MemoryStore:
    """
    Simple in-memory storage.

    This is only a v0.1 implementation.
    It can be replaced by database/vector storage later.
    """

    def __init__(self):
        self.items: list[str] = []

    def save(self, memory: str) -> None:
        """
        Save a memory item.
        """
        self.items.append(memory)

    def search(self, keyword: str) -> list[str]:
        """
        Search memories by keyword.
        """
        return [
            item
            for item in self.items
            if keyword.lower() in item.lower()
        ]

    def clear(self) -> None:
        """
        Remove all memories.
        """
        self.items.clear()