from dataclasses import replace
from datetime import datetime
from typing import Protocol

from app.modules.emotion.state import EmotionState


class EmotionPolicy(Protocol):
    def evaluate(
        self,
        state: EmotionState,
        message: str,
        occurred_at: datetime,
    ) -> EmotionState: ...


class RuleBasedEmotionPolicy:
    """Deterministic Companion emotion policy without user diagnosis."""

    RULES = (
        ("excited", ("太棒了", "激动", "迫不及待"), 0.9, 0.9, 0.9),
        ("happy", ("成功", "开心", "好消息", "太好了"), 0.7, 0.5, 0.7),
        ("concerned", ("困难", "失败", "累", "担心", "出错"), -0.3, 0.4, 0.6),
        ("sad", ("难过", "伤心", "失落"), -0.7, 0.3, 0.7),
        ("curious", ("为什么", "怎么", "新知识", "想知道", "好奇"), 0.4, 0.5, 0.6),
        ("calm", ("平静", "放松", "慢慢来"), 0.3, 0.2, 0.4),
    )

    def evaluate(
        self,
        state: EmotionState,
        message: str,
        occurred_at: datetime,
    ) -> EmotionState:
        emotion = "neutral"
        valence = arousal = intensity = 0.0
        for candidate, keywords, value, energy, strength in self.RULES:
            if any(keyword in message for keyword in keywords):
                emotion = candidate
                valence = value
                arousal = energy
                intensity = strength
                break
        return replace(
            state,
            dominant_emotion=emotion,
            valence=valence,
            arousal=arousal,
            intensity=intensity,
            updated_at=occurred_at,
        )
