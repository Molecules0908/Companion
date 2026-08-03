from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
import json
from pathlib import Path

import pytest

from benchmarks.device_runner import DeviceBenchmarkResult, DurationBenchmarkResult
from benchmarks.environment import EnvironmentSnapshot
from benchmarks.hardware_runner import HardwareBenchmarkResult
from benchmarks.report import (
    BENCHMARK_VERSION,
    BenchmarkReport,
    build_report,
    report_to_dict,
    serialize_report,
    write_report,
)


def duration_result(duration: int = 5) -> DurationBenchmarkResult:
    return DurationBenchmarkResult(
        duration=duration,
        warmup_latency=8.0,
        latencies=(10.0, 11.0, 12.0, 13.0, 14.0),
        average_latency=912.0,
        p50_latency=812.0,
        p95_latency=714.0,
        rtf=0.1234,
        realtime_level="companion_ready",
    )


def device_result(device: str) -> DeviceBenchmarkResult:
    return DeviceBenchmarkResult(
        device=device,
        model_load_time=120.0,
        warmup_time=25.0,
        tests=(duration_result(), duration_result(10)),
    )


def environment() -> EnvironmentSnapshot:
    return EnvironmentSnapshot(
        python_version="3.12.9",
        torch_version="2.7.1+cu128",
        funasr_version="1.3.0",
        cuda_available=True,
        cuda_version="12.8",
        gpu_name="NVIDIA GeForce RTX 5070 Ti Laptop GPU",
        gpu_total_memory=12_884_901_888,
        pytorch_cuda_version="12.8",
    )


def hardware_result(*, with_gpu: bool = True) -> HardwareBenchmarkResult:
    return HardwareBenchmarkResult(
        cpu_result=device_result("cpu"),
        gpu_result=device_result("cuda:0") if with_gpu else None,
        environment=environment(),
    )


def test_build_report_maps_environment_model_and_devices() -> None:
    created_at = datetime(2026, 8, 1, 5, 30, tzinfo=timezone.utc)

    report = build_report(hardware_result(), created_at=created_at)

    assert isinstance(report, BenchmarkReport)
    assert report.benchmark_version == BENCHMARK_VERSION == "0.68"
    assert report.created_at is created_at
    assert report.environment.python_version == "3.12.9"
    assert report.environment.torch_version == "2.7.1+cu128"
    assert report.environment.funasr_version == "1.3.0"
    assert report.environment.cuda_available is True
    assert report.environment.cuda_version == "12.8"
    assert report.environment.gpu_name == "NVIDIA GeForce RTX 5070 Ti Laptop GPU"
    assert report.environment.gpu_total_memory == 12_884_901_888
    assert report.environment.pytorch_cuda_version == "12.8"
    assert report.model.asr.name == "paraformer-zh"
    assert report.model.asr.revision == "v2.0.4"
    assert report.model.vad.name == "fsmn-vad"
    assert report.model.vad.revision == "v2.0.4"
    assert report.model.punctuation.name == "ct-punc"
    assert report.model.punctuation.revision == "v2.0.4"
    assert report.devices.cpu.device == "cpu"
    assert report.devices.gpu is not None
    assert report.devices.gpu.device == "cuda:0"


def test_build_report_reads_model_information_from_single_config_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import benchmarks.report as report_module

    replacement = type(
        "ReplacementConfig",
        (),
        {
            "asr_name": "configured-asr",
            "asr_revision": "asr-revision",
            "vad_name": "configured-vad",
            "vad_revision": "vad-revision",
            "punc_name": "configured-punc",
            "punc_revision": "punc-revision",
        },
    )()
    monkeypatch.setattr(report_module, "FUNASR_MODEL_CONFIG", replacement)

    report = build_report(hardware_result())

    assert report.model.asr.name == "configured-asr"
    assert report.model.asr.revision == "asr-revision"
    assert report.model.vad.name == "configured-vad"
    assert report.model.vad.revision == "vad-revision"
    assert report.model.punctuation.name == "configured-punc"
    assert report.model.punctuation.revision == "punc-revision"


def test_report_and_nested_models_are_immutable() -> None:
    report = build_report(hardware_result())

    with pytest.raises(FrozenInstanceError):
        report.benchmark_version = "changed"
    with pytest.raises(FrozenInstanceError):
        report.model.asr.revision = "master"


def test_device_conversion_uses_existing_statistics_without_recalculation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import benchmarks.statistics as statistics

    def fail(*_args, **_kwargs):
        raise AssertionError("report must not recalculate statistics")

    for name in (
        "average",
        "percentile50",
        "percentile95",
        "calculate_rtf",
        "classify_realtime",
    ):
        monkeypatch.setattr(statistics, name, fail)

    report = build_report(hardware_result())
    test = report.devices.cpu.tests[0]

    assert test.duration_seconds == 5
    assert test.runs == 5
    assert test.average_latency_ms == 912.0
    assert test.p50_latency_ms == 812.0
    assert test.p95_latency_ms == 714.0
    assert test.rtf == 0.1234
    assert test.realtime_level == "companion_ready"


def test_gpu_none_serializes_as_json_null_and_tuples_as_arrays() -> None:
    report = build_report(
        hardware_result(with_gpu=False),
        created_at=datetime(2026, 8, 1, 5, 30, tzinfo=timezone.utc),
    )

    payload = json.loads(serialize_report(report))

    assert payload["devices"]["gpu"] is None
    assert isinstance(payload["devices"]["cpu"]["tests"], list)
    assert payload["devices"]["cpu"]["tests"][0]["runs"] == 5
    assert payload["created_at"] == "2026-08-01T05:30:00Z"


def test_report_to_dict_contains_only_json_friendly_values() -> None:
    payload = report_to_dict(build_report(hardware_result()))

    serialized = json.dumps(payload, allow_nan=False)

    assert set(payload) == {
        "benchmark_version",
        "created_at",
        "environment",
        "model",
        "devices",
    }
    assert set(payload["environment"]) == {
        "python_version",
        "torch_version",
        "funasr_version",
        "cuda_available",
        "cuda_version",
        "gpu_name",
        "gpu_total_memory",
        "pytorch_cuda_version",
    }
    assert set(payload["model"]) == {"asr", "vad", "punctuation"}
    assert all(
        set(component) == {"name", "revision"}
        for component in payload["model"].values()
    )
    assert set(payload["devices"]) == {"cpu", "gpu"}
    for device in payload["devices"].values():
        assert set(device) == {
            "device",
            "model_load_time",
            "warmup_time",
            "tests",
        }
        for test in device["tests"]:
            assert set(test) == {
                "duration_seconds",
                "runs",
                "average_latency_ms",
                "p50_latency_ms",
                "p95_latency_ms",
                "rtf",
                "realtime_level",
            }
    assert "audio" not in serialized.casefold()
    assert "transcript" not in serialized.casefold()
    assert "conversation" not in serialized.casefold()


def test_write_report_atomically_replaces_target(tmp_path: Path) -> None:
    destination = tmp_path / "benchmark_report.json"
    destination.write_text('{"old":true}', encoding="utf-8")
    report = build_report(hardware_result(with_gpu=False))

    written = write_report(report, destination)

    assert written == destination
    assert json.loads(destination.read_text(encoding="utf-8"))[
        "benchmark_version"
    ] == "0.68"
    assert list(tmp_path.glob("*.tmp")) == []


def test_write_failure_preserves_existing_report_and_removes_temporary_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import benchmarks.report as report_module

    destination = tmp_path / "benchmark_report.json"
    old_report = '{"accepted":true}'
    destination.write_text(old_report, encoding="utf-8")

    def fail_replace(_source, _destination):
        raise OSError("replace failed")

    monkeypatch.setattr(report_module.os, "replace", fail_replace)

    with pytest.raises(OSError, match="replace failed"):
        write_report(build_report(hardware_result()), destination)

    assert destination.read_text(encoding="utf-8") == old_report
    assert list(tmp_path.glob("*.tmp")) == []


def test_open_failure_closes_descriptor_and_preserves_existing_report(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import benchmarks.report as report_module

    destination = tmp_path / "benchmark_report.json"
    old_report = '{"accepted":true}'
    destination.write_text(old_report, encoding="utf-8")

    def fail_open(*_args, **_kwargs):
        raise OSError("open failed")

    monkeypatch.setattr(report_module.os, "fdopen", fail_open)

    with pytest.raises(OSError, match="open failed"):
        write_report(build_report(hardware_result()), destination)

    assert destination.read_text(encoding="utf-8") == old_report
    assert list(tmp_path.glob("*.tmp")) == []


def test_build_report_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        build_report(hardware_result(), created_at=datetime(2026, 8, 1))
