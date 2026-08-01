from io import StringIO
from pathlib import Path

from benchmarks.benchmark_asr import DEFAULT_REPORT_PATH, main
from benchmarks.device_runner import DeviceBenchmarkResult, DurationBenchmarkResult
from benchmarks.environment import EnvironmentSnapshot
from benchmarks.hardware_runner import HardwareBenchmarkResult
from benchmarks.report import build_report


def _environment(*, cuda_available: bool = True) -> EnvironmentSnapshot:
    return EnvironmentSnapshot(
        python_version="3.12.0",
        torch_version="2.8.0",
        funasr_version="1.2.0",
        cuda_available=cuda_available,
        cuda_version="12.8" if cuda_available else None,
        gpu_name="RTX 5070 Ti" if cuda_available else None,
        gpu_total_memory=12_000_000_000 if cuda_available else None,
        pytorch_cuda_version="12.8" if cuda_available else None,
    )


def _device(device: str, rtf: float) -> DeviceBenchmarkResult:
    test = DurationBenchmarkResult(
        duration=5,
        warmup_latency=15.0,
        latencies=(10.0, 11.0, 12.0, 13.0, 14.0),
        average_latency=12.0,
        p50_latency=12.0,
        p95_latency=14.0,
        rtf=rtf,
        realtime_level="companion_ready",
    )
    return DeviceBenchmarkResult(
        device=device,
        model_load_time=100.0,
        warmup_time=15.0,
        tests=(test,),
    )


def _hardware_result() -> HardwareBenchmarkResult:
    return HardwareBenchmarkResult(
        cpu_result=_device("cpu", 0.05),
        gpu_result=_device("cuda:0", 0.01),
        environment=_environment(),
    )


class _Runner:
    def __init__(self, events: list[str], result: HardwareBenchmarkResult) -> None:
        self._events = events
        self._result = result

    async def run(self) -> HardwareBenchmarkResult:
        self._events.append("run")
        return self._result


def test_cli_runs_pipeline_in_order_and_prints_summary(tmp_path: Path) -> None:
    events: list[str] = []
    snapshot = _environment()
    hardware_result = _hardware_result()
    output = tmp_path / "report.json"
    stdout = StringIO()
    stderr = StringIO()

    def collect() -> EnvironmentSnapshot:
        events.append("environment")
        return snapshot

    def create_runner(received: EnvironmentSnapshot) -> _Runner:
        assert received is snapshot
        events.append("runner")
        return _Runner(events, hardware_result)

    def create_report(result: HardwareBenchmarkResult):
        assert result is hardware_result
        events.append("build")
        return build_report(result)

    def write(report, path: Path) -> Path:
        assert path == output
        events.append("write")
        return path

    exit_code = main(
        ["--output", str(output)],
        environment_collector=collect,
        hardware_runner_factory=create_runner,
        report_builder=create_report,
        report_writer=write,
        stdout=stdout,
        stderr=stderr,
    )

    assert exit_code == 0
    assert events == ["environment", "runner", "run", "build", "write"]
    summary = stdout.getvalue()
    assert "Companion ASR Benchmark Completed" in summary
    assert "paraformer-zh@v2.0.4" in summary
    assert "CPU" in summary and "0.050000" in summary
    assert "GPU" in summary and "0.010000" in summary
    assert str(output) in summary
    assert stderr.getvalue() == ""


def test_cli_uses_default_output_path() -> None:
    received_paths: list[Path] = []
    result = _hardware_result()

    exit_code = main(
        [],
        environment_collector=lambda: result.environment,
        hardware_runner_factory=lambda snapshot: _Runner([], result),
        report_writer=lambda report, path: received_paths.append(path) or path,
        stdout=StringIO(),
        stderr=StringIO(),
    )

    assert exit_code == 0
    assert received_paths == [DEFAULT_REPORT_PATH]


def test_cli_honors_custom_output_path(tmp_path: Path) -> None:
    custom_path = tmp_path / "custom" / "report.json"
    received_paths: list[Path] = []
    result = _hardware_result()

    exit_code = main(
        ["--output", str(custom_path)],
        environment_collector=lambda: result.environment,
        hardware_runner_factory=lambda snapshot: _Runner([], result),
        report_writer=lambda report, path: received_paths.append(path) or path,
        stdout=StringIO(),
        stderr=StringIO(),
    )

    assert exit_code == 0
    assert received_paths == [custom_path]


def test_cli_benchmark_failure_returns_one_without_touching_old_report(
    tmp_path: Path,
) -> None:
    output = tmp_path / "benchmark_report.json"
    output.write_text("old report", encoding="utf-8")
    writer_called = False
    stderr = StringIO()

    class FailingRunner:
        async def run(self) -> HardwareBenchmarkResult:
            raise RuntimeError("CUDA out of memory")

    def writer(report, path: Path) -> Path:
        nonlocal writer_called
        writer_called = True
        return path

    exit_code = main(
        ["--output", str(output)],
        environment_collector=_environment,
        hardware_runner_factory=lambda snapshot: FailingRunner(),
        report_writer=writer,
        stdout=StringIO(),
        stderr=stderr,
    )

    assert exit_code == 1
    assert writer_called is False
    assert output.read_text(encoding="utf-8") == "old report"
    assert "CUDA out of memory" in stderr.getvalue()


def test_cli_write_failure_returns_one_and_preserves_old_report(
    tmp_path: Path,
) -> None:
    output = tmp_path / "benchmark_report.json"
    output.write_text("old report", encoding="utf-8")
    result = _hardware_result()
    stderr = StringIO()

    def failing_writer(report, path: Path) -> Path:
        raise OSError("disk full")

    exit_code = main(
        ["--output", str(output)],
        environment_collector=lambda: result.environment,
        hardware_runner_factory=lambda snapshot: _Runner([], result),
        report_writer=failing_writer,
        stdout=StringIO(),
        stderr=stderr,
    )

    assert exit_code == 1
    assert output.read_text(encoding="utf-8") == "old report"
    assert "disk full" in stderr.getvalue()


def test_cli_environment_failure_stops_before_runner() -> None:
    runner_created = False
    stderr = StringIO()

    def fail_environment() -> EnvironmentSnapshot:
        raise RuntimeError("PyTorch is not installed")

    def create_runner(snapshot: EnvironmentSnapshot) -> _Runner:
        nonlocal runner_created
        runner_created = True
        return _Runner([], _hardware_result())

    exit_code = main(
        [],
        environment_collector=fail_environment,
        hardware_runner_factory=create_runner,
        stdout=StringIO(),
        stderr=stderr,
    )

    assert exit_code == 1
    assert runner_created is False
    assert "PyTorch is not installed" in stderr.getvalue()
