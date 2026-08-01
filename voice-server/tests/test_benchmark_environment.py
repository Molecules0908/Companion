from dataclasses import FrozenInstanceError
from types import SimpleNamespace

import pytest

from benchmarks.environment import (
    BenchmarkEnvironmentError,
    EnvironmentSnapshot,
    collect_environment,
    format_environment_report,
)


def module_loader_with(*, torch_module=None, funasr_module=None):
    def load(name: str):
        module = {"torch": torch_module, "funasr": funasr_module}.get(name)

        if module is None:
            raise ImportError(name)

        return module

    return load


def cuda_torch(*, available: bool):
    properties = SimpleNamespace(
        name="NVIDIA GeForce RTX 5070 Ti Laptop GPU",
        total_memory=12_884_901_888,
    )

    return SimpleNamespace(
        __version__="2.11.0+cu128",
        version=SimpleNamespace(cuda="12.8"),
        cuda=SimpleNamespace(
            is_available=lambda: available,
            get_device_properties=lambda _device: properties,
        ),
    )


def test_environment_snapshot_is_complete_and_immutable() -> None:
    snapshot = EnvironmentSnapshot(
        python_version="3.12.13",
        torch_version="2.11.0+cu128",
        funasr_version="1.4.0",
        cuda_available=True,
        cuda_version="12.8",
        gpu_name="NVIDIA GeForce RTX 5070 Ti Laptop GPU",
        gpu_total_memory=12_884_901_888,
        pytorch_cuda_version="12.8",
    )

    assert snapshot.gpu_total_memory == 12_884_901_888

    with pytest.raises(FrozenInstanceError):
        snapshot.gpu_name = "changed"


def test_collect_environment_reads_python_dependencies_and_cuda() -> None:
    snapshot = collect_environment(
        module_loader=module_loader_with(
            torch_module=cuda_torch(available=True),
            funasr_module=SimpleNamespace(__version__="1.4.0"),
        ),
        python_version_provider=lambda: "3.12.13",
    )

    assert snapshot == EnvironmentSnapshot(
        python_version="3.12.13",
        torch_version="2.11.0+cu128",
        funasr_version="1.4.0",
        cuda_available=True,
        cuda_version="12.8",
        gpu_name="NVIDIA GeForce RTX 5070 Ti Laptop GPU",
        gpu_total_memory=12_884_901_888,
        pytorch_cuda_version="12.8",
    )


def test_collect_environment_clears_gpu_fields_without_cuda() -> None:
    snapshot = collect_environment(
        module_loader=module_loader_with(
            torch_module=cuda_torch(available=False),
            funasr_module=SimpleNamespace(__version__="1.4.0"),
        ),
        python_version_provider=lambda: "3.12.13",
    )

    assert snapshot.cuda_available is False
    assert snapshot.cuda_version is None
    assert snapshot.pytorch_cuda_version is None
    assert snapshot.gpu_name is None
    assert snapshot.gpu_total_memory is None


def test_collect_environment_reports_missing_torch() -> None:
    with pytest.raises(
        BenchmarkEnvironmentError,
        match="PyTorch is not installed",
    ):
        collect_environment(
            module_loader=module_loader_with(
                funasr_module=SimpleNamespace(__version__="1.4.0")
            )
        )


def test_collect_environment_reports_missing_funasr() -> None:
    with pytest.raises(
        BenchmarkEnvironmentError,
        match="FunASR is not installed",
    ):
        collect_environment(
            module_loader=module_loader_with(
                torch_module=cuda_torch(available=False)
            )
        )


def test_collect_environment_uses_distribution_metadata_for_funasr_version() -> None:
    snapshot = collect_environment(
        module_loader=module_loader_with(
            torch_module=cuda_torch(available=False),
            funasr_module=SimpleNamespace(),
        ),
        distribution_version_provider=lambda name: {
            "funasr": "1.4.0"
        }[name],
    )

    assert snapshot.funasr_version == "1.4.0"


def test_collect_environment_rejects_missing_cuda_version() -> None:
    torch_module = cuda_torch(available=True)

    torch_module.version = SimpleNamespace(cuda=None)

    with pytest.raises(
        BenchmarkEnvironmentError,
        match="CUDA version is unavailable",
    ):
        collect_environment(
            module_loader=module_loader_with(
                torch_module=torch_module,
                funasr_module=SimpleNamespace(
                    __version__="1.4.0"
                ),
            )
        )


def test_format_environment_report_contains_human_readable_values() -> None:
    snapshot = EnvironmentSnapshot(
        python_version="3.12.13",
        torch_version="2.11.0+cu128",
        funasr_version="1.4.0",
        cuda_available=True,
        cuda_version="12.8",
        gpu_name="NVIDIA GeForce RTX 5070 Ti Laptop GPU",
        gpu_total_memory=12_884_901_888,
        pytorch_cuda_version="12.8",
    )

    report = format_environment_report(snapshot)

    assert "Python: 3.12.13" in report
    assert "PyTorch: 2.11.0+cu128" in report
    assert "FunASR: 1.4.0" in report
    assert "CUDA: available (runtime 12.8, PyTorch 12.8)" in report
    assert "GPU: NVIDIA GeForce RTX 5070 Ti Laptop GPU" in report
    assert "Memory: 12288.0 MB" in report


def test_format_environment_report_handles_cpu_only_environment() -> None:
    snapshot = EnvironmentSnapshot(
        python_version="3.12.13",
        torch_version="2.11.0+cpu",
        funasr_version="1.4.0",
        cuda_available=False,
        cuda_version=None,
        gpu_name=None,
        gpu_total_memory=None,
        pytorch_cuda_version=None,
    )

    report = format_environment_report(snapshot)

    assert "CUDA: unavailable" in report
    assert "GPU: unavailable" in report
    assert "Memory: unavailable" in report