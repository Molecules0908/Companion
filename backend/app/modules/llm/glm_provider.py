from app.core.llm.models import LLMResponse
from app.infrastructure.http.client import HTTPClient


class GLMProvider:
    _CHAT_COMPLETIONS_URL = (
        "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    )

    def __init__(
        self,
        api_key: str,
        model: str,
        client: HTTPClient,
        timeout: int = 30,
    ):
        self.api_key = api_key
        self.model = model
        self.client = client
        self.timeout = timeout

    async def generate(
        self,
        prompt: str,
    ) -> LLMResponse:
        if self.api_key == "":
            raise RuntimeError("GLM_API_KEY is not configured")

        response = await self.client.post(
            self._CHAT_COMPLETIONS_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            },
            timeout=self.timeout,
        )
        content = response["choices"][0]["message"]["content"]

        return LLMResponse(
            content=content,
            provider="glm",
            model=self.model,
        )
