from dataclasses import dataclass
import os

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    """
    Application configuration.
    """

    # LLM provider selection
    llm_provider: str = "mock"

    # DeepSeek configuration
    deepseek_api_key: str = ""
    deepseek_base_url: str = (
        "https://api.deepseek.com"
    )
    deepseek_model: str = "deepseek-chat"

    # GLM configuration
    glm_api_key: str = ""
    glm_model: str = "glm-4-flash"

    # HTTP configuration
    timeout: int = 30

    # Task persistence
    task_database_path: str = "data/task.db"

    # Memory persistence
    memory_database_path: str = "data/memory.db"

    # Conversation persistence
    conversation_database_path: str = (
        "data/conversation.db"
    )

    # Companion persistence
    companion_database_path: str = "data/companion.db"

    # Relationship persistence
    relationship_database_path: str = "data/relationship.db"

    # Companion emotion persistence
    emotion_database_path: str = "data/emotion.db"

    # Avatar persistence and active Avatar selection
    avatar_database_path: str = "data/avatar.db"
    avatar_id: str = "default"

    # Voice profile persistence and active voice selection
    voice_database_path: str = "data/voice.db"
    voice_id: str = "default"

    # Vision persistence
    vision_database_path: str = "data/vision.db"

    # Proactive runtime is independently enabled and defaults off
    proactive_enabled: bool = False
    proactive_channel: str = "desktop"


def get_settings() -> Settings:
    """
    Load settings from environment.
    """

    return Settings(
        llm_provider=os.getenv(
            "LLM_PROVIDER",
            "mock",
        ),
        deepseek_api_key=os.getenv(
            "DEEPSEEK_API_KEY",
            "",
        ),
        deepseek_base_url=os.getenv(
            "DEEPSEEK_BASE_URL",
            "https://api.deepseek.com",
        ),
        deepseek_model=os.getenv(
            "DEEPSEEK_MODEL",
            "deepseek-chat",
        ),
        glm_api_key=os.getenv(
            "GLM_API_KEY",
            "",
        ),
        glm_model=os.getenv(
            "GLM_MODEL",
            "glm-4-flash",
        ),
        timeout=int(
            os.getenv(
                "LLM_TIMEOUT",
                "30",
            )
        ),
        task_database_path=os.getenv(
            "TASK_DATABASE_PATH",
            "data/task.db",
        ),
        memory_database_path=os.getenv(
            "MEMORY_DATABASE_PATH",
            "data/memory.db",
        ),
        conversation_database_path=os.getenv(
            "CONVERSATION_DATABASE_PATH",
            "data/conversation.db",
        ),
        companion_database_path=os.getenv(
            "COMPANION_DATABASE_PATH",
            "data/companion.db",
        ),
        relationship_database_path=os.getenv(
            "RELATIONSHIP_DATABASE_PATH",
            "data/relationship.db",
        ),
        emotion_database_path=os.getenv(
            "EMOTION_DATABASE_PATH",
            "data/emotion.db",
        ),
        avatar_database_path=os.getenv(
            "AVATAR_DATABASE_PATH",
            "data/avatar.db",
        ),
        avatar_id=os.getenv("AVATAR_ID", "default"),
        voice_database_path=os.getenv(
            "VOICE_DATABASE_PATH",
            "data/voice.db",
        ),
        voice_id=os.getenv("VOICE_ID", "default"),
        vision_database_path=os.getenv(
            "VISION_DATABASE_PATH",
            "data/vision.db",
        ),
        proactive_enabled=os.getenv(
            "PROACTIVE_ENABLED",
            "false",
        ).strip().lower()
        in {"1", "true", "yes", "on"},
        proactive_channel=os.getenv(
            "PROACTIVE_CHANNEL",
            "desktop",
        ),
    )
