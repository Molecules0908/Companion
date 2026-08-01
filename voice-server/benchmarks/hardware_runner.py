"""Sequential CPU/GPU orchestration for the ASR hardware benchmark."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from benchmarks.device_runner import DeviceBenchmarkResult, DeviceBenchmarkRunner
from benchmarks.environment import EnvironmentSnapshot, collect_environment


class SingleDeviceRunner(Protocol):
    async def run(self, device: str) -> DeviceBenchmarkResult: ...


@dataclass(frozen=True, slots=True)
class HardwareBenchmarkResult:
    cpu_result: DeviceBenchmarkResult
    gpu_result: DeviceBenchmarkResult | None
    environment: EnvironmentSnapshot


class HardwareBenchmarkRunner:
    def __init__(
        self,
        *,
        device_runner: SingleDeviceRunner | None = None,
        environment_collector: Callable[[], EnvironmentSnapshot] = collect_environment,
    ) -> None:
        self._device_runner = (
            device_runner if device_runner is not None else DeviceBenchmarkRunner()
        )
        self._environment_collector = environment_collector

    async def run(self) -> HardwareBenchmarkResult:
        environment = self._environment_collector()
        cpu_result = await self._device_runner.run("cpu")
        gpu_result = (
            await self._device_runner.run("cuda:0")
            if environment.cuda_available
            else None
        )
        return HardwareBenchmarkResult(
            cpu_result=cpu_result,
            gpu_result=gpu_result,
            environment=environment,
        )
