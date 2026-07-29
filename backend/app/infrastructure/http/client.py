import httpx

from typing import Any


class HTTPClient:
    """
    Async HTTP client abstraction.
    """

    async def post(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
        timeout: int = 30,
    ) -> dict[str, Any]:
        """
        Send async POST request.
        """

        async with httpx.AsyncClient(
            timeout=timeout
        ) as client:

            response = await client.post(
                url,
                headers=headers,
                json=json,
            )

            response.raise_for_status()

            return response.json()