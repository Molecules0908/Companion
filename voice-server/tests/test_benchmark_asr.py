import asyncio
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import wave

import pytest

from benchmarks.benchmark_asr import (
    ASRBenchmarkError,
    calculate_rtf,
    create_benchmark_runtime,
    generate_test_audio,
    run_benchmark,
    save_report,
)
from config.settings import ASRSettings


def test_generate_test_audio_creates_deterministic_pcm_wav() -> None:
    first = generate_test_audio(5)
    second = generate_test_audio(5)

    assert first == second
    with wave.open(BytesIO(first), "rb") as wav_file:
        assert wav_file.getnchannels() == 1
        assert wav_file.getsampwidth() == 2
        assert wav_file.getframerate() == 16_000
        assert wav_file.getnframes() == 80_000
        assert wav_file.readframes(1) == b"\x00\x00"


@pytest.mark.parametrize("duration", [0, -1, 1.5, True])
def test_generate_test_audio_rejects_invalid_duration(duration: object) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        generate_test_audio(duration)  # type: ignore[arg-type]


def test_calculate_rtf_uses_seconds() -> None:
    assert calculate_rtf(120, 10) == pytest.approx(0.012)


@pytest.mark.parametrize(
    ("inference_time_ms", "duration"),
    [(-1, 10), (1, 0), (1, -1)],
)
def test_calculate_rtf_rejects_invalid_values(
    inference_time_ms: float,
    duration: float,
) -> None:
    with pytest.raises(ValueError):
        calculate_rtf(inference_time_ms, duration)


class FakeRuntime:
    def __init__(self, *, initialized: bool = True) -> None:
        self.initialized = initialized
        self.last_error = RuntimeError("model unavailable")
        self.received_audio: list[bytes] = []

    def initialize(self) -> bool:
        return self.initialized

    async def transcribe(self, audio: bytes) -> dict[str, str]:
        self.received_audio.append(audio)
        return {"text": "ignored benchmark transcript"}

    def get_diagnostics(self) -> dict[str, object]:
        return {
            "modelName": "paraformer-zh",
            "asrDevice": "cpu",
            "warmupTime": 42.5,
        }


def test_run_benchmark_returns_stable_report_without_user_data() -> None:
    runtime = FakeRuntime()
    times = iter([1.0, 1.2, 2.0, 2.05, 3.0, 3.1, 4.0, 4.3])

    report = asyncio.run(
        run_benchmark(runtime, durations=(5, 10, 30), clock=lambda: next(times))
    )

    assert report == {
        "model": "paraformer-zh",
        "device": "cpu",
        "loadTime": pytest.approx(200.0),
        "warmupTime": 42.5,
        "tests": [
            {
                "duration": 5,
                "inferenceTime": pytest.approx(50.0),
                "rtf": pytest.approx(0.01),
            },
            {
                "duration": 10,
                "inferenceTime": pytest.approx(100.0),
                "rtf": pytest.approx(0.01),
            },
            {
                "duration": 30,
                "inferenceTime": pytest.approx(300.0),
                "rtf": pytest.approx(0.01),
            },
        ],
    }
    assert len(runtime.received_audio) == 3
    for audio, duration in zip(runtime.received_audio, (5, 10, 30), strict=True):
        with wave.open(BytesIO(audio), "rb") as wav_file:
            assert wav_file.getnframes() == duration * 16_000
    serialized = json.dumps(report)
    assert "ignored benchmark transcript" not in serialized
    assert "audio" not in serialized.casefold()


def test_run_benchmark_reports_initialization_failure() -> None:
    with pytest.raises(ASRBenchmarkError, match="model unavailable"):
        asyncio.run(run_benchmark(FakeRuntime(initialized=False), durations=(5,)))


def test_run_benchmark_wraps_inference_failure() -> None:
    class FailingRuntime(FakeRuntime):
        async def transcribe(self, audio: bytes) -> dict[str, str]:
            raise RuntimeError("inference exploded")

    with pytest.raises(ASRBenchmarkError, match="5s.*inference exploded"):
        asyncio.run(run_benchmark(FailingRuntime(), durations=(5,)))


def test_create_benchmark_runtime_requires_funasr_provider() -> None:
    with pytest.raises(ASRBenchmarkError, match="COMPANION_ASR_PROVIDER=funasr"):
        create_benchmark_runtime(ASRSettings(provider="mock"))


def test_save_report_writes_json_atomically(tmp_path: Path) -> None:
    report = {
        "model": "paraformer-zh",
        "device": "cuda:0",
        "loadTime": 10.0,
        "warmupTime": 2.0,
        "tests": [],
    }
    created_at = datetime(2026, 8, 1, 5, 30, tzinfo=timezone.utc)

    path = save_report(
        report,
        results_dir=tmp_path,
        created_at=created_at,
        unique_id="a1b2c3d4",
    )

    assert path.name == "asr_benchmark_20260801T053000Z_cuda-0_a1b2c3d4.json"
    assert json.loads(path.read_text(encoding="utf-8")) == report
    assert list(tmp_path.glob("*.tmp")) == []
