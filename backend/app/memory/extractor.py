from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping, Protocol

from app.memory.types import MemoryType


@dataclass(frozen=True, slots=True)
class MemoryCandidate:
    type: MemoryType
    content: str
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.content.strip():
            raise ValueError("Memory candidate content must not be blank")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


class MemoryExtractor(Protocol):
    def extract(self, text: str) -> list[MemoryCandidate]: ...


class RuleBasedMemoryExtractor:
    """Conservative, replaceable extractor for explicit durable statements."""

    _RULES = (
        (MemoryType.IDENTITY, ("我叫", "我的名字是")),
        (MemoryType.PREFERENCE, ("我喜欢", "我偏好")),
        (MemoryType.GOAL, ("我的目标是", "我计划")),
        (MemoryType.HABIT, ("我每天", "我通常", "我习惯")),
        (MemoryType.RELATIONSHIP, ("是我的",)),
    )
    _NOISE = frozenset({"", "嗯", "哦", "好的", "谢谢", "知道了"})
    _TEMPORARY = ("今天", "现在", "暂时", "刚才")

    def extract(self, text: str) -> list[MemoryCandidate]:
        normalized = text.strip().rstrip("。！？!?.,，；;").strip()
        if normalized in self._NOISE or any(
            marker in normalized for marker in self._TEMPORARY
        ):
            return []
        for memory_type, markers in self._RULES:
            if any(marker in normalized for marker in markers):
                return [
                    MemoryCandidate(
                        type=memory_type,
                        content=normalized,
                        metadata={"extractor": "rule_based"},
                    )
                ]
        return []
