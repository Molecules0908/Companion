import asyncio
from dataclasses import FrozenInstanceError

import pytest

from benchmarks.device_runner import DeviceBenchmarkResult, DeviceBenchmarkRunner
from benchmarks.environment import EnvironmentSnapshot
from benchmarks.hardware_runner import HardwareBenchmarkResult, HardwareBenchmarkRunner


def environment(*, cuda_available: bool) -> EnvironmentSnapshot:
    return EnvironmentSnapshot(
        python_version="3.12.9",
        torch_version="2.7.1+cu128",
        funasr_version="1.3.0",
        cuda_available=cuda_available,
        cuda_version="12.8" if cuda_available else None,
        gpu_name="RTX 5070 Ti" if cuda_available else None,
        gpu_total_memory=12_884_901_888 if cuda_available else None,
        pytorch_cuda_version="12.8" if cuda_available else None,
    )


def device_result(device: str) -> DeviceBenchmarkResult:
    return DeviceBenchmarkResult(
        device=device,
        model_load_time=100.0,
        warmup_time=20.0,
        tests=(),
    )


class FakeDeviceRunner:
    def __init__(
        self,
        events: list[str],
        *,
        fail_device: str | None = None,
    ) -> None:
        self.events = events
        self.fail_device = fail_device

    async def run(self, device: str) -> DeviceBenchmarkResult:
        self.events.append(f"{device}:start")
        await asyncio.sleep(0)
        if device == self.fail_device:
            self.events.append(f"{device}:failed")
            raise RuntimeError(f"{device} failed")
        self.events.append(f"{device}:end")
        return device_result(device)


def test_hardware_runner_executes_cpu_then_gpu_sequentially() -> None:
    events: list[str] = []
    runner = HardwareBenchmarkRunner(
        device_runner=FakeDeviceRunner(events),
        environment_collector=lambda: events.append("environment")
        or environment(cuda_available=True),
    )

    result = asyncio.run(runner.run())

    assert events == [
        "environment",
        "cpu:start",
        "cpu:end",
        "cuda:0:start",
        "cuda:0:end",
    ]
    assert result.cpu_result.device == "cpu"
    assert result.gpu_result is not None
    assert result.gpu_result.device == "cuda:0"


def test_hardware_runner_skips_gpu_when_cuda_is_unavailable() -> None:
    events: list[str] = []
    snapshot = environment(cuda_available=False)
    runner = HardwareBenchmarkRunner(
        device_runner=FakeDeviceRunner(events),
        environment_collector=lambda: snapshot,
    )

    result = asyncio.run(runner.run())

    assert events == ["cpu:start", "cpu:end"]
    assert result.environment is snapshot
    assert result.gpu_result is None


def test_hardware_runner_preserves_falsy_injected_device_runner() -> None:
    events: list[str] = []

    class FalsyDeviceRunner(FakeDeviceRunner):
        def __bool__(self) -> bool:
            return False

    injected = FalsyDeviceRunner(events)
    runner = HardwareBenchmarkRunner(
        device_runner=injected,
        environment_collector=lambda: environment(cuda_available=False),
    )

    result = asyncio.run(runner.run())

    assert events == ["cpu:start", "cpu:end"]
    assert result.cpu_result.device == "cpu"


def test_hardware_benchmark_result_is_immutable() -> None:
    result = HardwareBenchmarkResult(
        cpu_result=device_result("cpu"),
        gpu_result=None,
        environment=environment(cuda_available=False),
    )

    with pytest.raises(FrozenInstanceError):
        result.gpu_result = device_result("cuda:0")


def test_cpu_failure_stops_before_gpu() -> None:
    events: list[str] = []
    runner = HardwareBenchmarkRunner(
        device_runner=FakeDeviceRunner(events, fail_device="cpu"),
        environment_collector=lambda: environment(cuda_available=True),
    )

    with pytest.raises(RuntimeError, match="cpu failed"):
        asyncio.run(runner.run())

    assert events == ["cpu:start", "cpu:failed"]


def test_gpu_failure_propagates_after_cpu_completion() -> None:
    events: list[str] = []
    runner = HardwareBenchmarkRunner(
        device_runner=FakeDeviceRunner(events, fail_device="cuda:0"),
        environment_collector=lambda: environment(cuda_available=True),
    )

    with pytest.raises(RuntimeError, match="cuda:0 failed"):
        asyncio.run(runner.run())

    assert events == [
        "cpu:start",
        "cpu:end",
        "cuda:0:start",
        "cuda:0:failed",
    ]


def test_cpu_and_gpu_create_distinct_runtime_and_model_manager_instances() -> None:
    runtimes = []

    class Runtime:
        def __init__(self) -> None:
            self.last_error = None
            self.service = object()
            self.model_manager = object()

        def initialize(self) -> bool:
            return True

        async def transcribe(self, _audio: bytes) -> dict[str, str]:
            return {"text": "discarded"}

        def get_diagnostics(self) -> dict[str, float]:
            return {"modelLoadTime": 1.0, "warmupTime": 1.0}

    def runtime_factory(_device: str) -> Runtime:
        runtime = Runtime()
        runtimes.append(runtime)
        return runtime

    device_runner = DeviceBenchmarkRunner(
        runtime_factory=runtime_factory,
        runtime_cleanup=lambda _runtime, _device: None,
        durations=(5,),
        sample_count=1,
        clock=iter([float(value) for value in range(8)]).__next__,
    )
    runner = HardwareBenchmarkRunner(
        device_runner=device_runner,
        environment_collector=lambda: environment(cuda_available=True),
    )

    result = asyncio.run(runner.run())

    assert len(runtimes) == 2
    assert runtimes[0] is not runtimes[1]
    assert runtimes[0].model_manager is not runtimes[1].model_manager
    assert result.cpu_result is not result.gpu_result
