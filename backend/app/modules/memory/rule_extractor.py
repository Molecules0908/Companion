from app.core.memory import MemoryCandidate


class RuleBasedMemoryExtractor:
    """Extract explicitly stated Memory using deterministic rules."""

    _RULES = (
        ("我的名字是", "name", "profile"),
        ("我叫", "name", "profile"),
        ("我喜欢", "interest", "interest"),
        ("我希望你", "preference", "preference"),
        ("以后请", "preference", "preference"),
    )
    _TRAILING_PUNCTUATION = "。！？!?.,，；;"

    def extract(
        self,
        message: str,
        user_id: str,
    ) -> list[MemoryCandidate]:
        del user_id
        stripped = message.strip()
        normalized = stripped.rstrip(
            self._TRAILING_PUNCTUATION
        ).rstrip()
        for prefix, key, category in self._RULES:
            if normalized.startswith(prefix):
                value = normalized[len(prefix) :].strip()
                if not value:
                    return []
                if key == "name" and value in {"什么", "谁"}:
                    return []
                return [
                    MemoryCandidate(
                        key=key,
                        value=value,
                        category=category,
                    )
                ]
        return []
