from app.core.emotion import EmotionState


class RuleBasedEmotionDetector:
    """Detect only explicitly configured emotion keywords."""

    EMOTION_ORDER = (
        "tired",
        "sad",
        "happy",
        "angry",
        "anxious",
    )
    RULES = {
        "tired": ("累", "疲惫", "困", "压力大"),
        "sad": ("难过", "伤心", "失落"),
        "happy": ("开心", "高兴", "哈哈"),
        "angry": ("生气", "愤怒"),
        "anxious": ("焦虑", "紧张", "担心"),
    }

    def detect(self, message: str) -> EmotionState:
        candidates: list[tuple[int, int, int, str]] = []
        for emotion_index, emotion in enumerate(
            self.EMOTION_ORDER
        ):
            for keyword_index, keyword in enumerate(
                self.RULES[emotion]
            ):
                position = message.find(keyword)
                if position >= 0:
                    candidates.append(
                        (
                            position,
                            emotion_index,
                            keyword_index,
                            emotion,
                        )
                    )

        if not candidates:
            return EmotionState(
                emotion="neutral",
                intensity=0.0,
            )

        emotion = min(candidates)[3]
        return EmotionState(
            emotion=emotion,
            intensity=1.0,
        )
