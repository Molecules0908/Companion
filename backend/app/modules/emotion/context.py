from dataclasses import dataclass

from app.modules.emotion.state import EmotionState


@dataclass(frozen=True, kw_only=True, slots=True)
class EmotionContext:
    dominant_emotion: str
    valence: float
    arousal: float
    intensity: float


class EmotionContextBuilder:
    def build(self, state: EmotionState) -> EmotionContext:
        return EmotionContext(
            dominant_emotion=state.dominant_emotion,
            valence=state.valence,
            arousal=state.arousal,
            intensity=state.intensity,
        )
