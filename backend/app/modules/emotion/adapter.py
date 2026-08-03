from dataclasses import dataclass

from app.modules.emotion.state import EmotionState


@dataclass(frozen=True, kw_only=True, slots=True)
class LegacyCompanionEmotion:
    current: str
    intensity: float


class LegacyEmotionAdapter:
    """Convert the former in-memory shape at compatibility boundaries."""

    def to_emotion_state(
        self,
        user_id: str,
        legacy: LegacyCompanionEmotion,
    ) -> EmotionState:
        return EmotionState(
            user_id=user_id,
            dominant_emotion=legacy.current,
            arousal=legacy.intensity,
            intensity=legacy.intensity,
        )
