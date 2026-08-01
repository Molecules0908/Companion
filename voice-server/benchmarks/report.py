"""JSON-friendly report conversion and atomic persistence for ASR benchmarks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from benchmarks.device_runner import DeviceBenchmarkResult, DurationBenchmarkResult
from benchmarks.hardware_runner import HardwareBenchmarkResult
from services.asr.model_config import FUNASR_MODEL_CONFIG


BENCHMARK_VERSION = "0.68"


@dataclass(frozen=True, slots=True)
class EnvironmentReport:
    python_version: str
    torch_version: str
    funasr_version: str
    cuda_available: bool
    cuda_version: str | None
    gpu_name: str | None
    gpu_total_memory: int | None
    pytorch_cuda_version: str | None


@dataclass(frozen=True, slots=True)
class ModelComponentReport:
    name: str
    revision: str


@dataclass(frozen=True, slots=True)
class ModelReport:
    asr: ModelComponentReport
    vad: ModelComponentReport
    punctuation: ModelComponentReport


@dataclass(frozen=True, slots=True)
class DurationReport:
    duration_seconds: int
    runs: int
    average_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    rtf: float
    realtime_level: str


@dataclass(frozen=True, slots=True)
class DeviceReport:
    device: str
    model_load_time: float
    warmup_time: float
    tests: tuple[DurationReport, ...]


@dataclass(frozen=True, slots=True)
class DevicesReport:
    cpu: DeviceReport
    gpu: DeviceReport | None


@dataclass(frozen=True, slots=True)
class BenchmarkReport:
    benchmark_version: str
    created_at: datetime
    environment: EnvironmentReport
    model: ModelReport
    devices: DevicesReport


def build_report(
    result: HardwareBenchmarkResult,
    *,
    created_at: datetime | None = None,
) -> BenchmarkReport:
    timestamp = created_at or datetime.now(timezone.utc)
    if timestamp.utcoffset() is None:
        raise ValueError("Report created_at must be timezone-aware")
    timestamp = timestamp.astimezone(timezone.utc)
    snapshot = result.environment
    return BenchmarkReport(
        benchmark_version=BENCHMARK_VERSION,
        created_at=timestamp,
        environment=EnvironmentReport(
            python_version=snapshot.python_version,
            torch_version=snapshot.torch_version,
            funasr_version=snapshot.funasr_version,
            cuda_available=snapshot.cuda_available,
            cuda_version=snapshot.cuda_version,
            gpu_name=snapshot.gpu_name,
            gpu_total_memory=snapshot.gpu_total_memory,
            pytorch_cuda_version=snapshot.pytorch_cuda_version,
        ),
        model=ModelReport(
            asr=ModelComponentReport(
                name=FUNASR_MODEL_CONFIG.asr_name,
                revision=FUNASR_MODEL_CONFIG.asr_revision,
            ),
            vad=ModelComponentReport(
                name=FUNASR_MODEL_CONFIG.vad_name,
                revision=FUNASR_MODEL_CONFIG.vad_revision,
            ),
            punctuation=ModelComponentReport(
                name=FUNASR_MODEL_CONFIG.punc_name,
                revision=FUNASR_MODEL_CONFIG.punc_revision,
            ),
        ),
        devices=DevicesReport(
            cpu=_convert_device(result.cpu_result),
            gpu=(
                _convert_device(result.gpu_result)
                if result.gpu_result is not None
                else None
            ),
        ),
    )


def report_to_dict(report: BenchmarkReport) -> dict[str, Any]:
    payload = asdict(report)
    payload["created_at"] = _format_utc(report.created_at)
    return payload


def serialize_report(report: BenchmarkReport) -> str:
    return json.dumps(
        report_to_dict(report),
        ensure_ascii=False,
        indent=2,
        allow_nan=False,
    ) + "\n"


def write_report(report: BenchmarkReport, path: str | Path) -> Path:
    destination = Path(path)
    serialized = serialize_report(report)
    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.",
        suffix=".tmp",
        dir=destination.parent,
    )
    temporary_path = Path(temporary_name)
    descriptor_open = True
    try:
        output_file = os.fdopen(descriptor, "w", encoding="utf-8")
        descriptor_open = False
        with output_file as output:
            output.write(serialized)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary_path, destination)
    except BaseException as error:
        if descriptor_open:
            try:
                os.close(descriptor)
            except OSError as close_error:
                error.add_note(f"Temporary descriptor cleanup failed: {close_error}")
        try:
            temporary_path.unlink(missing_ok=True)
        except OSError as unlink_error:
            error.add_note(f"Temporary file cleanup failed: {unlink_error}")
        raise
    return destination


def _convert_device(result: DeviceBenchmarkResult) -> DeviceReport:
    return DeviceReport(
        device=result.device,
        model_load_time=result.model_load_time,
        warmup_time=result.warmup_time,
        tests=tuple(_convert_duration(test) for test in result.tests),
    )


def _convert_duration(result: DurationBenchmarkResult) -> DurationReport:
    return DurationReport(
        duration_seconds=result.duration,
        runs=len(result.latencies),
        average_latency_ms=result.average_latency,
        p50_latency_ms=result.p50_latency,
        p95_latency_ms=result.p95_latency,
        rtf=result.rtf,
        realtime_level=result.realtime_level,
    )


def _format_utc(value: datetime) -> str:
    if value.utcoffset() is None:
        raise ValueError("Report created_at must be timezone-aware")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
