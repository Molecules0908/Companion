from app.core.contracts.llm import LLMProvider
from app.core.config.settings import Settings
from app.infrastructure.http.client import HTTPClient
from app.plugins.llm.models import LLMResponse


class DeepSeekLLM(LLMProvider):
    """
    DeepSeek LLM provider.

    Responsible for calling DeepSeek API
    through HTTPClient.
    """

    def __init__(
        self,
        settings: Settings,
        client: HTTPClient,
    ):
        self.settings = settings
        self.client = client

    async def generate(
        self,
        prompt: str,
    ) -> str:
        """
        Generate response from DeepSeek.
        """

        url = (
            f"{self.settings.deepseek_base_url}"
            "/chat/completions"
        )

        headers = {
            "Authorization": (
                f"Bearer "
                f"{self.settings.deepseek_api_key}"
            ),
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.settings.deepseek_model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
        }

        response = await self.client.post(
            url,
            headers=headers,
            json=payload,
            timeout=self.settings.timeout,
        )

        result = LLMResponse(
            content=(
                response["choices"][0]
                ["message"]
                ["content"]
            )
        )

        return result.content