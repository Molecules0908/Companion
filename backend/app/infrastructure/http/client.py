from typing import Any


class HTTPClient:
    """
    Basic async HTTP client abstraction.
    """

    async def post(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Send POST request.

        Real HTTP implementation will be added later.
        """

        return {}