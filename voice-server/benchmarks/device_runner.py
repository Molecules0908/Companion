"""Single-device execution for the independent ASR benchmark."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
import gc
from inspect import isawaitable
from time import perf_counter
from typing import Any, Protocol

from benchmarks import statistics
from benchmarks.benchmark_asr import generate_test_audio
from config.settings import ASRSettings
from services.asr.runtime import ASRRuntime


SUPPORTED_BENCHMARK_DEVICES = frozenset({"cpu", "cuda:0"})
DEFAULT_DURATIONS = (5, 10, 30)
DEFAULT_SAMPLE_COUNT = 5


class DeviceBenchmarkError(RuntimeError):
    """Raised when a single-device benchmark cannot complete."""


class BenchmarkRuntime(Protocol):
    last_error: BaseException | None

    def initialize(self) -> bool: ...

    async def transcribe(self, audio: bytes) -> Mapping[str, str]: ...

    def get_diagnostics(self) -> Mapping[str, object]: ...


@dataclass(frozen=True, slots=True)
class DurationBenchmarkResult:
    duration: int
    warmup_latency: float
    latencies: tuple[float, ...]
    average_latency: float
    p50_latency: float
    p95_latency: float
    rtf: float
    realtime_level: str


@dataclass(frozen=True, slots=True)
class DeviceBenchmarkResult:
    device: str
    model_load_time: float
    warmup_time: float
    tests: tuple[DurationBenchmarkResult, ...]


def create_runtime(device: str) -> ASRRuntime:
    environment_settings = ASRSettings.from_environment()
    settings = ASRSettings(
        provider="funasr",
        device=device,
        max_audio_bytes=environment_settings.max_audio_bytes,
        allow_download=environment_settings.allow_download,
    )
    return ASRRuntime(settings)


async def cleanup_runtime(runtime: BenchmarkRuntime, device: str) -> None:
    cleanup_errors: list[BaseException] = []
    targets = (
        runtime,
        getattr(runtime, "service", None),
        getattr(runtime, "model_manager", None),
    )
    seen_targets: set[int] = set()
    try:
        for target in targets:
            if target is None or id(target) in seen_targets:
                continue
            seen_targets.add(id(target))
            cleanup_method = _find_cleanup_method(target)
            if cleanup_method is None:
                continue
            try:
                cleanup_result = cleanup_method()
                if isawaitable(cleanup_result):
                    await cleanup_result
            except BaseException as error:
                cleanup_errors.append(error)
    finally:
        if hasattr(runtime, "service"):
            setattr(runtime, "service", None)
        if hasattr(runtime, "model_manager"):
            setattr(runtime, "model_manager", None)
        gc.collect()
        if device == "cuda:0":
            try:
                import torch
            except ImportError:
                pass
            else:
                try:
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except BaseException as error:
                    cleanup_errors.append(error)

    if cleanup_errors:
        primary_error = cleanup_errors[0]
        for additional_error in cleanup_errors[1:]:
            primary_error.add_note(
                f"Additional cleanup failure: "
                f"{type(additional_error).__name__}: {additional_error}"
            )
        raise primary_error


class DeviceBenchmarkRunner:
    def __init__(
        self,
        *,
        runtime_factory: Callable[[str], BenchmarkRuntime] = create_runtime,
        runtime_cleanup: Callable[[BenchmarkRuntime, str], object] = cleanup_runtime,
        durations: Iterable[int] = DEFAULT_DURATIONS,
        sample_count: int = DEFAULT_SAMPLE_COUNT,
        statistics_module: Any = statistics,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        self._runtime_factory = runtime_factory
        self._runtime_cleanup = runtime_cleanup
        self._durations = tuple(durations)
        self._sample_count = sample_count
        self._statistics = statistics_module
        self._clock = clock

    async def run(self, device: str) -> DeviceBenchmarkResult:
        if device not in SUPPORTED_BENCHMARK_DEVICES:
            raise ValueError(f"Unsupported benchmark device: {device}")
        self._validate_sampling()

        runtime = self._runtime_factory(device)
        try:
            initialized = await asyncio.to_thread(runtime.initialize)
            if not initialized:
                detail = runtime.last_error or "unknown initialization error"
                raise DeviceBenchmarkError(
                    f"ASR runtime initialization failed: {detail}"
                )

            diagnostics = runtime.get_diagnostics()
            tests = tuple(
                [
                    await self._run_duration(runtime, duration)
                    for duration in self._durations
                ]
            )
            result = DeviceBenchmarkResult(
                device=device,
                model_load_time=self._diagnostic_time(
                    diagnostics,
                    "modelLoadTime",
                ),
                warmup_time=self._diagnostic_time(diagnostics, "warmupTime"),
                tests=tests,
            )
        except BaseException as primary_error:
            try:
                await self._cleanup(runtime, device)
            except BaseException as cleanup_error:
                primary_error.add_note(
                    f"Benchmark cleanup failed: "
                    f"{type(cleanup_error).__name__}: {cleanup_error}"
                )
            raise
        else:
            await self._cleanup(runtime, device)
            return result

    async def _run_duration(
        self,
        runtime: BenchmarkRuntime,
        duration: int,
    ) -> DurationBenchmarkResult:
        audio = generate_test_audio(duration)
        warmup_latency = await self._measure_inference(runtime, audio)
        latencies = tuple(
            [
                await self._measure_inference(runtime, audio)
                for _ in range(self._sample_count)
            ]
        )
        latency_values = list(latencies)
        rtfs = [
            self._statistics.calculate_rtf(latency / 1_000, duration)
            for latency in latencies
        ]
        average_rtf = self._statistics.average(rtfs)
        return DurationBenchmarkResult(
            duration=duration,
            warmup_latency=warmup_latency,
            latencies=latencies,
            average_latency=self._statistics.average(latency_values),
            p50_latency=self._statistics.percentile50(latency_values),
            p95_latency=self._statistics.percentile95(latency_values),
            rtf=average_rtf,
            realtime_level=self._statistics.classify_realtime(average_rtf),
        )

    async def _measure_inference(
        self,
        runtime: BenchmarkRuntime,
        audio: bytes,
    ) -> float:
        started = self._clock()
        await runtime.transcribe(audio)
        return max(0.0, (self._clock() - started) * 1_000)

    def _validate_sampling(self) -> None:
        if not self._durations or any(
            isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration <= 0
            for duration in self._durations
        ):
            raise ValueError("Benchmark durations must be positive integers")
        if (
            isinstance(self._sample_count, bool)
            or not isinstance(self._sample_count, int)
            or self._sample_count <= 0
        ):
            raise ValueError("Benchmark sample count must be a positive integer")

    async def _cleanup(
        self,
        runtime: BenchmarkRuntime,
        device: str,
    ) -> None:
        result = self._runtime_cleanup(runtime, device)
        if isawaitable(result):
            await result

    @staticmethod
    def _diagnostic_time(
        diagnostics: Mapping[str, object],
        key: str,
    ) -> float:
        value = diagnostics.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise DeviceBenchmarkError(f"ASR diagnostics contain invalid {key}")
        return float(value)


def _find_cleanup_method(target: object) -> Callable[[], object] | None:
    if target is None:
        return None
    for method_name in ("close", "shutdown", "dispose"):
        method = getattr(target, method_name, None)
        if callable(method):
            return method
    return None
