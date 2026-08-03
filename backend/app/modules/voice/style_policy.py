from app.core.companion import CompanionProfile
from app.core.voice import VoiceProfile, VoiceStyle
from app.modules.emotion.state import EmotionState


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


class VoiceStylePolicy:
    """Derive provider-neutral voice expression from request snapshots."""

    def resolve(
        self,
        personality: CompanionProfile | None,
        voice_profile: VoiceProfile,
        emotion: EmotionState | None,
    ) -> VoiceStyle:
        del voice_profile
        warmth = personality.traits.warmth if personality is not None else 0.5
        formality = personality.traits.formality if personality is not None else 0.5
        rate = 0.5 - (formality - 0.5) * 0.1
        pitch = 0.5 + (warmth - 0.5) * 0.125
        strength = 0.4
        tone = "warm" if warmth >= 0.65 else "neutral"

        if emotion is not None:
            amount = emotion.intensity
            if emotion.dominant_emotion == "excited":
                rate += 0.2 * amount
                strength += 0.4 * amount
                tone = "bright"
            elif emotion.dominant_emotion in {"concerned", "sad"}:
                rate -= 0.2 * amount
                strength += 0.1 * amount
                tone = "warm"
            elif emotion.dominant_emotion == "happy":
                rate += 0.1 * amount
                strength += 0.2 * amount
                tone = "friendly"

        return VoiceStyle(
            speaking_rate=_clamp(rate),
            pitch=_clamp(pitch),
            emotion_strength=_clamp(strength),
            tone=tone,
        )
