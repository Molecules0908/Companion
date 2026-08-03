"""Independent, opt-in benchmark runner for the configured FunASR runtime."""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
from time import perf_counter
from typing import Any, Protocol, TextIO
from uuid import uuid4
import wave


if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.modules.setdefault("benchmarks.benchmark_asr", sys.modules[__name__])

from config.settings import ASRSettings  # noqa: E402
from services.asr.base import ASRError  # noqa: E402
from services.asr.runtime import ASRRuntime  # noqa: E402
DEFAULT_DURATIONS = (5, 10, 30)
DEFAULT_RESULTS_DIR = Path(__file__).resolve().parent / "results"
DEFAULT_REPORT_PATH = DEFAULT_RESULTS_DIR / "benchmark_report.json"


class ASRBenchmarkError(RuntimeError):
    """Raised when an ASR benchmark cannot produce a valid report."""


class BenchmarkRuntime(Protocol):
    last_error: BaseException | None

    def initialize(self) -> bool: ...

    async def transcribe(self, audio: bytes) -> Mapping[str, str]: ...

    def get_diagnostics(self) -> Mapping[str, object]: ...


def generate_test_audio(duration_sec: int, *, sample_rate: int = 16_000) -> bytes:
    """Generate deterministic mono 16-bit PCM silence without touching disk."""

    if (
        isinstance(duration_sec, bool)
        or not isinstance(duration_sec, int)
        or duration_sec <= 0
    ):
        raise ValueError("Audio duration must be a positive integer")
    if (
        isinstance(sample_rate, bool)
        or not isinstance(sample_rate, int)
        or sample_rate <= 0
    ):
        raise ValueError("Sample rate must be a positive integer")

    frame_count = duration_sec * sample_rate
    buffer = BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * frame_count)
    return buffer.getvalue()


def calculate_rtf(inference_time_ms: float, audio_duration_sec: float) -> float:
    """Calculate real-time factor from milliseconds and audio seconds."""

    if inference_time_ms < 0:
        raise ValueError("Inference time cannot be negative")
    if audio_duration_sec <= 0:
        raise ValueError("Audio duration must be positive")
    return (inference_time_ms / 1_000) / audio_duration_sec


def create_benchmark_runtime(settings: ASRSettings | None = None) -> ASRRuntime:
    """Build a fresh runtime so benchmark work is isolated from the server runtime."""

    resolved_settings = settings or ASRSettings.from_environment()
    if resolved_settings.provider != "funasr":
        raise ASRBenchmarkError(
            "Benchmark requires COMPANION_ASR_PROVIDER=funasr"
        )
    return ASRRuntime(resolved_settings)


async def run_benchmark(
    runtime: BenchmarkRuntime,
    *,
    durations: Iterable[int] = DEFAULT_DURATIONS,
    clock: Callable[[], float] = perf_counter,
) -> dict[str, Any]:
    """Load, warm up, and benchmark a runtime without retaining ASR output."""

    benchmark_durations = tuple(durations)
    for duration in benchmark_durations:
        if (
            isinstance(duration, bool)
            or not isinstance(duration, int)
            or duration <= 0
        ):
            raise ASRBenchmarkError("Benchmark durations must be positive integers")

    load_started = clock()
    try:
        initialized = await asyncio.to_thread(runtime.initialize)
    except Exception as error:
        raise ASRBenchmarkError(f"ASR runtime initialization failed: {error}") from error
    load_time_ms = _elapsed_ms(load_started, clock())
    if not initialized:
        detail = runtime.last_error or "unknown initialization error"
        raise ASRBenchmarkError(f"ASR runtime initialization failed: {detail}")

    diagnostics = runtime.get_diagnostics()
    model = _required_diagnostic(diagnostics, "modelName")
    device = _required_diagnostic(diagnostics, "asrDevice")
    warmup_time_ms = _numeric_diagnostic(diagnostics, "warmupTime")

    tests: list[dict[str, int | float]] = []
    for duration in benchmark_durations:
        try:
            audio = generate_test_audio(duration)
        except Exception as error:
            raise ASRBenchmarkError(
                f"Failed to generate {duration}s benchmark audio: {error}"
            ) from error

        inference_started = clock()
        try:
            await runtime.transcribe(audio)
        except Exception as error:
            raise ASRBenchmarkError(
                f"ASR inference failed for {duration}s audio: {error}"
            ) from error
        inference_time_ms = _elapsed_ms(inference_started, clock())
        tests.append({
            "duration": duration,
            "inferenceTime": inference_time_ms,
            "rtf": calculate_rtf(inference_time_ms, duration),
        })

    return {
        "model": model,
        "device": device,
        "loadTime": load_time_ms,
        "warmupTime": warmup_time_ms,
        "tests": tests,
    }


def save_report(
    report: Mapping[str, object],
    *,
    results_dir: Path = DEFAULT_RESULTS_DIR,
    created_at: datetime | None = None,
    unique_id: str | None = None,
) -> Path:
    """Atomically save a benchmark report under the ignored results directory."""

    timestamp = created_at or datetime.now(timezone.utc)
    if timestamp.utcoffset() is None:
        raise ValueError("Report timestamp must be timezone-aware")
    timestamp = timestamp.astimezone(timezone.utc)
    device = _sanitize_filename(str(report.get("device", "unknown")))
    report_id = _sanitize_filename(unique_id or uuid4().hex[:8])
    filename = (
        f"asr_benchmark_{timestamp.strftime('%Y%m%dT%H%M%SZ')}"
        f"_{device}_{report_id}.json"
    )

    results_dir.mkdir(parents=True, exist_ok=True)
    destination = results_dir / filename
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{filename}.", suffix=".tmp", dir=results_dir
    )
    temporary_path = Path(temporary_name)
    try:
        with open(descriptor, "w", encoding="utf-8") as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write("\n")
        temporary_path.replace(destination)
    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise
    return destination


# Kept below the legacy audio helper because DeviceBenchmarkRunner imports that
# helper while the CLI imports DeviceBenchmarkRunner through this orchestration layer.
from benchmarks.environment import (  # noqa: E402
    EnvironmentSnapshot,
    collect_environment,
)
from benchmarks.hardware_runner import (  # noqa: E402
    HardwareBenchmarkResult,
    HardwareBenchmarkRunner,
)
from benchmarks.report import (  # noqa: E402
    BenchmarkReport,
    build_report,
    write_report,
)


def create_hardware_runner(
    environment: EnvironmentSnapshot,
) -> HardwareBenchmarkRunner:
    """Create the orchestrator while reusing the CLI's one environment snapshot."""

    return HardwareBenchmarkRunner(environment_collector=lambda: environment)


def main(
    argv: list[str] | None = None,
    *,
    environment_collector: Callable[[], EnvironmentSnapshot] = collect_environment,
    hardware_runner_factory: Callable[
        [EnvironmentSnapshot], HardwareBenchmarkRunner
    ] = create_hardware_runner,
    report_builder: Callable[[HardwareBenchmarkResult], BenchmarkReport] = build_report,
    report_writer: Callable[[BenchmarkReport, Path], Path] = write_report,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        description="Run the isolated Companion CPU/GPU ASR benchmark."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=(
            "JSON report path "
            "(default: benchmarks/results/benchmark_report.json)."
        ),
    )
    args = parser.parse_args(argv)
    output_stream = stdout if stdout is not None else sys.stdout
    error_stream = stderr if stderr is not None else sys.stderr

    try:
        environment = environment_collector()
        runner = hardware_runner_factory(environment)
        result = asyncio.run(runner.run())
        report = report_builder(result)
        report_path = report_writer(report, args.output)
    except Exception as error:
        print(
            f"Companion ASR Benchmark Failed: {error}",
            file=error_stream,
        )
        return 1

    print(_format_summary(report, report_path), file=output_stream)
    return 0


def _format_summary(report: BenchmarkReport, report_path: Path) -> str:
    lines = [
        "Companion ASR Benchmark Completed",
        "",
        "Model:",
        f"{report.model.asr.name}@{report.model.asr.revision}",
        "",
        "CPU:",
    ]
    lines.extend(_format_device_rtfs(report.devices.cpu.tests))
    lines.extend(("", "GPU:"))
    if report.devices.gpu is None:
        lines.append("skipped (CUDA unavailable)")
    else:
        lines.extend(_format_device_rtfs(report.devices.gpu.tests))
    lines.extend(("", "Report:", str(report_path)))
    return "\n".join(lines)


def _format_device_rtfs(tests: Iterable[object]) -> list[str]:
    return [
        f"{test.duration_seconds}s RTF: {test.rtf:.6f}"
        for test in tests
    ]


def _elapsed_ms(start: float, end: float) -> float:
    return max(0.0, (end - start) * 1_000)


def _required_diagnostic(diagnostics: Mapping[str, object], key: str) -> str:
    value = diagnostics.get(key)
    if not isinstance(value, str) or not value:
        raise ASRBenchmarkError(f"ASR diagnostics missing {key}")
    return value


def _numeric_diagnostic(diagnostics: Mapping[str, object], key: str) -> float:
    value = diagnostics.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ASRBenchmarkError(f"ASR diagnostics contain invalid {key}")
    return float(value)


def _sanitize_filename(value: str) -> str:
    safe = "".join(
        character if character.isalnum() or character in "-_" else "-"
        for character in value
    )
    return safe.strip("-") or "unknown"


if __name__ == "__main__":
    raise SystemExit(main())
