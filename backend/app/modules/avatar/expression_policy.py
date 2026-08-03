from dataclasses import replace
from datetime import datetime
from typing import Protocol

from app.core.avatar import AvatarState
from app.modules.emotion.state import EmotionState


class ExpressionPolicy(Protocol):
    def map_emotion(
        self,
        emotion: EmotionState,
        baseline: AvatarState,
        *,
        now: datetime,
    ) -> AvatarState: ...


class RuleBasedExpressionPolicy:
    _MAPPING = {
        "happy": ("happy", "wave"),
        "concerned": ("concerned", "nod"),
        "sad": ("concerned", "nod"),
        "curious": ("thinking", "thinking"),
        "excited": ("happy", "celebrating"),
        "calm": ("idle", "none"),
        "neutral": ("idle", "none"),
    }

    def map_emotion(self, emotion, baseline, *, now):
        expression, action = self._MAPPING.get(
            emotion.dominant_emotion,
            ("idle", "none"),
        )
        return replace(
            baseline,
            status="idle",
            expression=expression,
            action=action,
            updated_at=now,
        )
