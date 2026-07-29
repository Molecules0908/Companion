import pytest

from app.core.memory import (
    MemoryCandidate,
    MemoryExtractor,
)
from app.modules.memory.mock_extractor import MockMemoryExtractor
from app.modules.memory.rule_extractor import (
    RuleBasedMemoryExtractor,
)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            "我叫黄郝辉",
            MemoryCandidate(
                key="name",
                value="黄郝辉",
                category="profile",
            ),
        ),
        (
            "我的名字是黄郝辉",
            MemoryCandidate(
                key="name",
                value="黄郝辉",
                category="profile",
            ),
        ),
        (
            "我喜欢研究AI",
            MemoryCandidate(
                key="interest",
                value="研究AI",
                category="interest",
            ),
        ),
        (
            "我希望你回答温柔一点",
            MemoryCandidate(
                key="preference",
                value="回答温柔一点",
                category="preference",
            ),
        ),
        (
            "以后请简洁回答",
            MemoryCandidate(
                key="preference",
                value="简洁回答",
                category="preference",
            ),
        ),
    ],
)
def test_rule_extractor_handles_explicit_memory_phrases(
    message,
    expected,
):
    extractor = RuleBasedMemoryExtractor()

    assert isinstance(extractor, MemoryExtractor)
    assert extractor.extract(message, "system-user") == [
        expected
    ]


def test_rule_extractor_trims_whitespace_and_trailing_punctuation():
    extractor = RuleBasedMemoryExtractor()

    assert extractor.extract(
        "  我的名字是黄郝辉！？  ",
        "user-a",
    ) == [
        MemoryCandidate(
            key="name",
            value="黄郝辉",
            category="profile",
        )
    ]


@pytest.mark.parametrize(
    "message",
    [
        "今天天气不错",
        "",
        "   ",
        "我叫。",
        "我叫什么？",
        "我的名字是什么?",
        "我喜欢！",
        "以后请？",
    ],
)
def test_rule_extractor_returns_empty_for_unsupported_or_empty_values(
    message,
):
    extractor = RuleBasedMemoryExtractor()

    first = extractor.extract(message, "user-a")
    second = extractor.extract(message, "user-a")

    assert first == []
    assert second == []
    assert first is not second


def test_mock_extractor_records_calls_and_returns_fresh_lists():
    candidate = MemoryCandidate(
        key="name",
        value="黄郝辉",
        category="profile",
    )
    configured = [candidate]
    extractor = MockMemoryExtractor(configured)
    configured.clear()

    first = extractor.extract("我叫黄郝辉", "user-a")
    first.clear()
    second = extractor.extract("我叫什么？", "user-a")

    assert second == [candidate]
    assert extractor.calls == [
        ("我叫黄郝辉", "user-a"),
        ("我叫什么？", "user-a"),
    ]


def test_mock_extractor_propagates_configured_exception():
    error = RuntimeError("extract failed")
    extractor = MockMemoryExtractor(error=error)

    with pytest.raises(RuntimeError) as exc_info:
        extractor.extract("hello", "user-a")

    assert exc_info.value is error
