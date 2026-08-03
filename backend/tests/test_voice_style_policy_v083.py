from app.core.companion import CompanionProfile, PersonalityTraits
from app.core.voice import VoiceProfile
from app.modules.emotion.state import EmotionState
from app.modules.voice.style_policy import VoiceStylePolicy


def profile(warmth=0.8, formality=0.3):
    return CompanionProfile(
        name="Companion",
        personality="supportive",
        speaking_style="friendly",
        traits=PersonalityTraits(warmth=warmth, formality=formality),
    )


def test_personality_defines_base_voice_style():
    style = VoiceStylePolicy().resolve(
        profile(0.9, 0.2), VoiceProfile.default(), None
    )
    assert style.tone == "warm"
    assert style.pitch == 0.55


def test_excited_emotion_increases_rate_and_strength():
    policy = VoiceStylePolicy()
    base = policy.resolve(profile(), VoiceProfile.default(), None)
    excited = policy.resolve(
        profile(),
        VoiceProfile.default(),
        EmotionState(user_id="u", dominant_emotion="excited", intensity=0.8),
    )
    assert excited.speaking_rate > base.speaking_rate
    assert excited.emotion_strength > base.emotion_strength


def test_concerned_emotion_slows_voice_and_keeps_values_bounded():
    style = VoiceStylePolicy().resolve(
        profile(),
        VoiceProfile.default(),
        EmotionState(user_id="u", dominant_emotion="concerned", intensity=1.0),
    )
    assert style.speaking_rate < 0.5
    assert style.tone == "warm"
    assert 0 <= style.emotion_strength <= 1

