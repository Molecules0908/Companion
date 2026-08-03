from datetime import UTC, datetime

import pytest

from app.modules.emotion.policy import RuleBasedEmotionPolicy
from app.modules.emotion.state import EmotionState


@pytest.mark.parametrize(
    ("message", "emotion"),
    [
        ("项目成功了，这是好消息", "happy"),
        ("这件事遇到了困难，我有点累", "concerned"),
        ("我想知道这个新知识为什么成立", "curious"),
        ("太棒了，我非常激动", "excited"),
        ("今天有点难过和失落", "sad"),
        ("先放松一下，慢慢来", "calm"),
        ("今天吃了午饭", "neutral"),
    ],
)
def test_rule_policy_maps_explicit_text_to_candidate(message, emotion) -> None:
    original = EmotionState(user_id="user-a")
    now = datetime(2026, 8, 3, 12, tzinfo=UTC)

    candidate = RuleBasedEmotionPolicy().evaluate(original, message, now)

    assert candidate.dominant_emotion == emotion
    assert candidate.user_id == "user-a"
    assert candidate.created_at == original.created_at
    assert candidate.updated_at == now
    assert original.dominant_emotion == "neutral"
