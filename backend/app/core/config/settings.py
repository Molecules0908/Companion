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

    # HTTP configuration
    timeout: int = 30

    # Memory configuration
    memory_database_path: str = "data/memory.db"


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
        timeout=int(
            os.getenv(
                "LLM_TIMEOUT",
                "30",
            )
        ),
        memory_database_path=os.getenv(
            "MEMORY_DATABASE_PATH",
            "data/memory.db",
        ),
    )
