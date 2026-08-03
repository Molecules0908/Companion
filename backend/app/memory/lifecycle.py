from dataclasses import replace
from datetime import UTC, datetime

from app.memory.models import Memory
from app.memory.service import MemoryService


class MemoryLifecycleService:
    def __init__(self, service: MemoryService) -> None:
        self.service = service

    def reinforce(self, memory_id: str, *, amount: float = 0.1) -> Memory:
        memory = self._required(memory_id)
        metadata = dict(memory.metadata)
        metadata["reinforcement_count"] = int(
            metadata.get("reinforcement_count", 0)
        ) + 1
        metadata["last_reinforced_at"] = datetime.now(UTC).isoformat()
        return self._save(memory, min(1.0, memory.importance + amount), metadata)

    def update_importance(self, memory_id: str, importance: float) -> Memory:
        memory = self._required(memory_id)
        return self._save(memory, importance, dict(memory.metadata))

    def decay(self, memory_id: str, *, amount: float = 0.05) -> Memory:
        memory = self._required(memory_id)
        metadata = dict(memory.metadata)
        metadata["decay_count"] = int(metadata.get("decay_count", 0)) + 1
        metadata["last_decayed_at"] = datetime.now(UTC).isoformat()
        return self._save(memory, max(0.0, memory.importance - amount), metadata)

    def _required(self, memory_id: str) -> Memory:
        memory = self.service.get_memory(memory_id)
        if memory is None:
            raise KeyError(f"Memory not found: {memory_id}")
        return memory

    def _save(self, memory: Memory, importance: float, metadata: dict) -> Memory:
        updated = replace(
            memory,
            importance=importance,
            metadata=metadata,
            updated_at=datetime.now(UTC),
        )
        return self.service.save_memory(updated)
