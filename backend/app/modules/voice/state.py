from dataclasses import dataclass
from enum import Enum


class AudioStatus(str, Enum):
    """Current status of the voice audio pipeline."""

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"


@dataclass
class VoiceState:
    """Current listening and audio-processing state."""

    is_listening: bool
    current_audio_status: AudioStatus
