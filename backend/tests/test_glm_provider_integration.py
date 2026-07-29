import asyncio
import os

import pytest

from app.infrastructure.http.client import HTTPClient
from app.modules.llm import GLMProvider


def test_glm_provider_live_api():
    api_key = os.getenv("GLM_API_KEY", "")
    if api_key == "":
        pytest.skip("GLM_API_KEY is not configured")

    model = os.getenv("GLM_MODEL", "glm-4-flash")
    provider = GLMProvider(
        api_key=api_key,
        model=model,
        client=HTTPClient(),
    )

    response = asyncio.run(
        provider.generate(
            "Reply with a short greeting."
        )
    )

    assert response.content.strip()
    assert response.provider == "glm"
    assert response.model == model
