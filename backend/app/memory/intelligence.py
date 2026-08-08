from app.memory.extractor import MemoryExtractor, RuleBasedMemoryExtractor
from app.memory.importance import (
    MemoryImportanceEvaluator,
    RuleBasedImportanceEvaluator,
)
from app.memory.lifecycle import MemoryLifecycleService
from app.memory.models import Memory
from app.memory.policy import DefaultMemoryPolicy, MemoryPolicy
from app.memory.service import MemoryService


class MemoryIntelligenceService:
    """Coordinates extraction, evaluation, policy and persistence."""

    def __init__(
        self,
        service: MemoryService,
        *,
        extractor: MemoryExtractor | None = None,
        evaluator: MemoryImportanceEvaluator | None = None,
        policy: MemoryPolicy | None = None,
        lifecycle: MemoryLifecycleService | None = None,
    ) -> None:
        self.service = service
        self.extractor = extractor or RuleBasedMemoryExtractor()
        self.evaluator = evaluator or RuleBasedImportanceEvaluator()
        self.policy = policy or DefaultMemoryPolicy(evaluator=self.evaluator)
        self.lifecycle = lifecycle or MemoryLifecycleService(service)

    def process(self, user_id: str, text: str) -> list[Memory]:
        results: list[Memory] = []
        for candidate in self.extractor.extract(text):
            decision = self.policy.decide(candidate)
            if not decision.should_store:
                continue
            existing = next(
                (
                    item
                    for item in self.service.search_memories(
                        candidate.content, user_id=user_id, limit=20
                    )
                    if item.content == candidate.content
                    or candidate.content.endswith(item.content)
                ),
                None,
            )
            if existing is not None:
                results.append(self.lifecycle.reinforce(existing.id))
                continue
            results.append(
                self.service.create_memory(
                    type=decision.memory_type,
                    content=candidate.content,
                    importance=decision.importance,
                    metadata=candidate.metadata,
                    user_id=user_id,
                )
            )
        return results
