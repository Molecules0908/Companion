from datetime import UTC, datetime

import pytest

from app.core.avatar import AvatarState
from app.modules.avatar.expression_policy import RuleBasedExpressionPolicy
from app.modules.emotion.state import EmotionState


@pytest.mark.parametrize(
    ("emotion", "expression", "action"),
    [
        ("happy", "happy", "wave"),
        ("concerned", "concerned", "nod"),
        ("sad", "concerned", "nod"),
        ("curious", "thinking", "thinking"),
        ("excited", "happy", "celebrating"),
        ("calm", "idle", "none"),
        ("neutral", "idle", "none"),
    ],
)
def test_expression_policy_maps_companion_emotion(
    emotion, expression, action
) -> None:
    now = datetime(2026, 8, 3, tzinfo=UTC)
    baseline = AvatarState.default()

    candidate = RuleBasedExpressionPolicy().map_emotion(
        EmotionState(user_id="user-a", dominant_emotion=emotion),
        baseline,
        now=now,
    )

    assert candidate.avatar_id == baseline.avatar_id
    assert candidate.expression == expression
    assert candidate.action == action
    assert candidate.updated_at == now
