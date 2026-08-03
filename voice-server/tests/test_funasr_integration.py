import os
from pathlib import Path

import pytest

from services.asr.funasr_asr import FunASRService


@pytest.mark.skipif(
    os.getenv("COMPANION_RUN_FUNASR_TESTS") != "1",
    reason="requires optional FunASR dependencies and local model access",
)
@pytest.mark.anyio
async def test_real_funasr_model_can_be_initialized() -> None:
    audio_path = os.getenv("COMPANION_FUNASR_TEST_AUDIO")
    if not audio_path:
        pytest.skip("COMPANION_FUNASR_TEST_AUDIO is not configured")

    service = FunASRService(device=os.getenv("COMPANION_ASR_DEVICE", "auto"))
    result = await service.transcribe(Path(audio_path).read_bytes())

    assert isinstance(result["text"], str)
