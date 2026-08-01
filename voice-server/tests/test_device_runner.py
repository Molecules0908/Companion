import asyncio
from dataclasses import FrozenInstanceError
from io import BytesIO
from types import SimpleNamespace
import wave

import pytest

from benchmarks import statistics
from benchmarks.device_runner import (
    cleanup_runtime,
    DeviceBenchmarkResult,
    DeviceBenchmarkRunner,
    DurationBenchmarkResult,
)


class FakeRuntime:
    def __init__(self, events: list[str], *, fail_at: int | None = None) -> None:
        self.events = events
        self.fail_at = fail_at
        self.calls = 0
        self.last_error = None
        self.service = object()
        self.model_manager = object()

    def initialize(self) -> bool:
        self.events.append("load")
        return True

    async def transcribe(self, audio: bytes) -> dict[str, str]:
        self.calls += 1
        with wave.open(BytesIO(audio), "rb") as wav_file:
            duration = wav_file.getnframes() // wav_file.getframerate()
        self.events.append(f"transcribe:{duration}:{self.calls}")
        if self.calls == self.fail_at:
            raise RuntimeError("inference failed")
        return {"text": "discarded"}

    def get_diagnostics(self) -> dict[str, float]:
        return {"modelLoadTime": 120.0, "warmupTime": 25.0}


class IncrementingClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        current = self.value
        self.value += 0.01
        return current


def test_result_models_are_immutable() -> None:
    duration = DurationBenchmarkResult(
        duration=5,
        warmup_latency=10.0,
        latencies=(10.0,) * 5,
        average_latency=10.0,
        p50_latency=10.0,
        p95_latency=10.0,
        rtf=0.002,
        realtime_level="companion_ready",
    )
    result = DeviceBenchmarkResult(
        device="cpu",
        model_load_time=120.0,
        warmup_time=25.0,
        tests=(duration,),
    )

    with pytest.raises(FrozenInstanceError):
        result.device = "cuda:0"
    assert duration.latencies == (10.0,) * 5


def test_runner_creates_requested_runtime_and_cleans_up_in_order() -> None:
    events: list[str] = []
    runtimes: list[FakeRuntime] = []

    def runtime_factory(device: str) -> FakeRuntime:
        events.append(f"create:{device}")
        runtime = FakeRuntime(events)
        runtimes.append(runtime)
        return runtime

    runner = DeviceBenchmarkRunner(
        runtime_factory=runtime_factory,
        runtime_cleanup=lambda runtime, device: events.append(
            f"cleanup:{device}:{runtime.calls}"
        ),
        clock=IncrementingClock(),
    )

    result = asyncio.run(runner.run("cpu"))

    assert result.device == "cpu"
    assert events[0:2] == ["create:cpu", "load"]
    durations = [
        int(event.split(":")[1])
        for event in events
        if event.startswith("transcribe:")
    ]
    assert durations == [5] * 6 + [10] * 6 + [30] * 6
    assert events[-1] == "cleanup:cpu:18"
    assert runtimes[0].calls == 18


def test_runner_uses_one_warmup_and_five_samples_for_each_duration() -> None:
    events: list[str] = []
    runtime = FakeRuntime(events)
    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda _device: runtime,
        runtime_cleanup=lambda _runtime, _device: None,
        clock=IncrementingClock(),
    )

    result = asyncio.run(runner.run("cuda:0"))

    assert [test.duration for test in result.tests] == [5, 10, 30]
    assert all(len(test.latencies) == 5 for test in result.tests)
    assert all(test.warmup_latency == pytest.approx(10.0) for test in result.tests)
    assert all(test.latencies == pytest.approx((10.0,) * 5) for test in result.tests)
    assert runtime.calls == 3 * (1 + 5)


def test_warmup_latency_is_excluded_from_statistics() -> None:
    events: list[str] = []
    runtime = FakeRuntime(events)
    times = iter([
        0.00, 1.00,  # 5s warmup: deliberately slow
        2.00, 2.01, 2.10, 2.12, 2.20, 2.23, 2.30, 2.34, 2.40, 2.45,
    ])
    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda _device: runtime,
        runtime_cleanup=lambda _runtime, _device: None,
        durations=(5,),
        clock=lambda: next(times),
    )

    result = asyncio.run(runner.run("cpu"))
    test = result.tests[0]

    assert test.warmup_latency == pytest.approx(1_000.0)
    assert test.latencies == pytest.approx((10.0, 20.0, 30.0, 40.0, 50.0))
    assert test.average_latency == pytest.approx(30.0)
    assert test.p50_latency == pytest.approx(30.0)
    assert test.p95_latency == pytest.approx(50.0)
    assert test.rtf == pytest.approx(0.006)
    assert test.realtime_level == "companion_ready"


def test_runner_delegates_all_statistics_to_statistics_module() -> None:
    calls: list[tuple[str, object]] = []
    spy = SimpleNamespace(
        average=lambda values: calls.append(("average", tuple(values)))
        or statistics.average(values),
        percentile50=lambda values: calls.append(("p50", tuple(values)))
        or statistics.percentile50(values),
        percentile95=lambda values: calls.append(("p95", tuple(values)))
        or statistics.percentile95(values),
        calculate_rtf=lambda inference, audio: calls.append(
            ("rtf", (inference, audio))
        )
        or statistics.calculate_rtf(inference, audio),
        classify_realtime=lambda rtf: calls.append(("classify", rtf))
        or statistics.classify_realtime(rtf),
    )
    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda _device: FakeRuntime([]),
        runtime_cleanup=lambda _runtime, _device: None,
        durations=(5,),
        statistics_module=spy,
        clock=IncrementingClock(),
    )

    asyncio.run(runner.run("cpu"))

    rtf_calls = [value for name, value in calls if name == "rtf"]
    assert len(rtf_calls) == 5
    assert all(inference == pytest.approx(0.01) for inference, _ in rtf_calls)
    assert all(audio == 5 for _, audio in rtf_calls)
    average_calls = [value for name, value in calls if name == "average"]
    assert average_calls[0] == pytest.approx((0.002,) * 5)
    assert average_calls[1] == pytest.approx((10.0,) * 5)
    assert [value for name, value in calls if name == "p50"][0] == pytest.approx(
        (10.0,) * 5
    )
    assert [value for name, value in calls if name == "p95"][0] == pytest.approx(
        (10.0,) * 5
    )
    assert [value for name, value in calls if name == "classify"] == pytest.approx(
        [0.002]
    )


def test_runner_cleans_up_when_inference_fails() -> None:
    events: list[str] = []
    runtime = FakeRuntime(events, fail_at=2)
    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda _device: runtime,
        runtime_cleanup=lambda _runtime, device: events.append(f"cleanup:{device}"),
        durations=(5,),
        clock=IncrementingClock(),
    )

    with pytest.raises(RuntimeError, match="inference failed"):
        asyncio.run(runner.run("cuda:0"))

    assert events[-1] == "cleanup:cuda:0"


def test_cleanup_failure_does_not_hide_inference_failure() -> None:
    runtime = FakeRuntime([], fail_at=2)

    def fail_cleanup(_runtime, _device):
        raise RuntimeError("cleanup failed")

    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda _device: runtime,
        runtime_cleanup=fail_cleanup,
        durations=(5,),
        clock=IncrementingClock(),
    )

    with pytest.raises(RuntimeError, match="inference failed") as captured:
        asyncio.run(runner.run("cpu"))

    assert any("cleanup failed" in note for note in captured.value.__notes__)


def test_default_cleanup_calls_service_close_and_releases_references() -> None:
    events: list[str] = []

    class Service:
        async def close(self) -> None:
            events.append("close")

    runtime = SimpleNamespace(service=Service(), model_manager=object())

    asyncio.run(cleanup_runtime(runtime, "cpu"))

    assert events == ["close"]
    assert runtime.service is None
    assert runtime.model_manager is None


def test_default_cleanup_releases_runtime_service_and_model_manager() -> None:
    events: list[str] = []

    class Resource:
        def __init__(self, name: str) -> None:
            self.name = name

        async def close(self) -> None:
            events.append(self.name)

    runtime = SimpleNamespace(
        close=Resource("runtime").close,
        service=Resource("service"),
        model_manager=Resource("model-manager"),
    )

    asyncio.run(cleanup_runtime(runtime, "cpu"))

    assert events == ["runtime", "service", "model-manager"]
    assert runtime.service is None
    assert runtime.model_manager is None


def test_runner_rejects_unknown_device_before_runtime_creation() -> None:
    created: list[str] = []
    runner = DeviceBenchmarkRunner(
        runtime_factory=lambda device: created.append(device),
    )

    with pytest.raises(ValueError, match="Unsupported benchmark device"):
        asyncio.run(runner.run("auto"))

    assert created == []
