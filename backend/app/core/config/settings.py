from dataclasses import dataclass
import os


@dataclass
class Settings:
    """
    Application configuration.
    """

    deepseek_api_key: str = ""
    deepseek_base_url: str = (
        "https://api.deepseek.com"
    )
    deepseek_model: str = "deepseek-chat"
    timeout: int = 30


def get_settings() -> Settings:
    """
    Load settings from environment.
    """

    return Settings(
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
    )