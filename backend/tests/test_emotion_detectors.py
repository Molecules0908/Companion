import pytest

from app.core.emotion import EmotionState
from app.modules.emotion.mock_detector import MockEmotionDetector
from app.modules.emotion.rule_detector import (
    RuleBasedEmotionDetector,
)


@pytest.mark.parametrize(
    ("message", "emotion"),
    [
        ("今天真的很累", "tired"),
        ("最近感觉很疲惫", "tired"),
        ("我好困", "tired"),
        ("最近压力大", "tired"),
        ("今天有点难过", "sad"),
        ("我很伤心", "sad"),
        ("有些失落", "sad"),
        ("今天很开心", "happy"),
        ("见到你很高兴", "happy"),
        ("哈哈，真有趣", "happy"),
        ("我现在很生气", "angry"),
        ("这让我感到愤怒", "angry"),
        ("最近有些焦虑", "anxious"),
        ("明天面试很紧张", "anxious"),
        ("我有点担心", "anxious"),
    ],
)
def test_rule_detector_maps_explicit_keywords(
    message,
    emotion,
):
    result = RuleBasedEmotionDetector().detect(message)

    assert result == EmotionState(
        emotion=emotion,
        intensity=1.0,
    )


def test_rule_detector_returns_neutral_without_match():
    result = RuleBasedEmotionDetector().detect(
        "今天天气不错"
    )

    assert result == EmotionState(
        emotion="neutral",
        intensity=0.0,
    )


def test_rule_detector_uses_earliest_keyword_position():
    detector = RuleBasedEmotionDetector()

    assert detector.detect(
        "开心但是有点累"
    ).emotion == "happy"
    assert detector.detect(
        "累但是仍然开心"
    ).emotion == "tired"


def test_rule_detector_declaration_order_is_stable():
    assert RuleBasedEmotionDetector.EMOTION_ORDER == (
        "tired",
        "sad",
        "happy",
        "angry",
        "anxious",
    )


def test_mock_detector_returns_configured_state():
    state = EmotionState(emotion="sad", intensity=0.4)
    detector = MockEmotionDetector(state)

    assert detector.detect("anything") is state
    assert detector.messages == ["anything"]


def test_mock_detector_propagates_configured_exception():
    error = RuntimeError("detection failed")
    detector = MockEmotionDetector(
        EmotionState(emotion="neutral", intensity=0.0),
        error=error,
    )

    with pytest.raises(RuntimeError) as exc_info:
        detector.detect("anything")

    assert exc_info.value is error
