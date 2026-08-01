"""Read-only environment inspection for real ASR benchmark runs."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import version as distribution_version
import platform
from types import ModuleType
from typing import Any


class BenchmarkEnvironmentError(RuntimeError):
    """Raised when the real benchmark environment cannot be inspected."""


@dataclass(frozen=True, slots=True)
class EnvironmentSnapshot:
    python_version: str
    torch_version: str
    funasr_version: str
    cuda_available: bool
    cuda_version: str | None
    gpu_name: str | None
    gpu_total_memory: int | None
    pytorch_cuda_version: str | None


def collect_environment(
    *,
    module_loader: Callable[[str], ModuleType | Any] = import_module,
    python_version_provider: Callable[[], str] = platform.python_version,
    distribution_version_provider: Callable[[str], str] = distribution_version,
) -> EnvironmentSnapshot:
    """Collect dependency and CUDA metadata without loading an ASR model."""

    torch_module = _load_dependency(
        "torch",
        display_name="PyTorch",
        module_loader=module_loader,
    )
    funasr_module = _load_dependency(
        "funasr",
        display_name="FunASR",
        module_loader=module_loader,
    )
    torch_version = _read_version(
        torch_module,
        "PyTorch",
        distribution_name="torch",
        distribution_version_provider=distribution_version_provider,
    )
    funasr_version = _read_version(
        funasr_module,
        "FunASR",
        distribution_name="funasr",
        distribution_version_provider=distribution_version_provider,
    )

    try:
        cuda_available = bool(torch_module.cuda.is_available())
    except BenchmarkEnvironmentError:
        raise
    except Exception as error:
        raise BenchmarkEnvironmentError(
            f"CUDA availability check failed: {type(error).__name__}"
        ) from error

    if not cuda_available:
        return EnvironmentSnapshot(
            python_version=python_version_provider(),
            torch_version=torch_version,
            funasr_version=funasr_version,
            cuda_available=False,
            cuda_version=None,
            gpu_name=None,
            gpu_total_memory=None,
            pytorch_cuda_version=None,
        )

    try:
        properties = torch_module.cuda.get_device_properties(0)

        gpu_name = str(properties.name)
        gpu_total_memory = int(properties.total_memory)

        cuda_version = _optional_string(
            torch_module.version.cuda
        )

        if cuda_version is None:
            raise BenchmarkEnvironmentError(
                "CUDA version is unavailable"
            )

        pytorch_cuda_version = cuda_version

    except BenchmarkEnvironmentError:
        raise

    except Exception as error:
        raise BenchmarkEnvironmentError(
            f"CUDA environment inspection failed: {type(error).__name__}"
        ) from error
    return EnvironmentSnapshot(
        python_version=python_version_provider(),
        torch_version=torch_version,
        funasr_version=funasr_version,
        cuda_available=True,
        cuda_version=cuda_version,
        gpu_name=gpu_name,
        gpu_total_memory=gpu_total_memory,
        pytorch_cuda_version=pytorch_cuda_version,
    )


def format_environment_report(snapshot: EnvironmentSnapshot) -> str:
    """Format an environment snapshot without changing its data."""

    if snapshot.cuda_available:
        cuda = (
            f"available (runtime {snapshot.cuda_version}, "
            f"PyTorch {snapshot.pytorch_cuda_version})"
        )
        gpu = snapshot.gpu_name or "unavailable"
        memory = (
            f"{snapshot.gpu_total_memory / (1024 * 1024):.1f} MB"
            if snapshot.gpu_total_memory is not None
            else "unavailable"
        )
    else:
        cuda = "unavailable"
        gpu = "unavailable"
        memory = "unavailable"

    return "\n".join((
        f"Python: {snapshot.python_version}",
        f"PyTorch: {snapshot.torch_version}",
        f"FunASR: {snapshot.funasr_version}",
        f"CUDA: {cuda}",
        f"GPU: {gpu}",
        f"Memory: {memory}",
    ))


def _load_dependency(
    module_name: str,
    *,
    display_name: str,
    module_loader: Callable[[str], ModuleType | Any],
) -> ModuleType | Any:
    try:
        return module_loader(module_name)
    except ImportError as error:
        raise BenchmarkEnvironmentError(
            f"{display_name} is not installed"
        ) from error


def _read_version(
    module: ModuleType | Any,
    display_name: str,
    *,
    distribution_name: str,
    distribution_version_provider: Callable[[str], str],
) -> str:
    version = getattr(module, "__version__", None)
    if isinstance(version, str) and version:
        return version
    try:
        version = distribution_version_provider(distribution_name)
    except Exception as error:
        raise BenchmarkEnvironmentError(
            f"{display_name} version is unavailable"
        ) from error
    if not isinstance(version, str) or not version:
        raise BenchmarkEnvironmentError(f"{display_name} version is unavailable")
    return version


def _format_cuda_runtime_version(raw_version: object) -> str:
    if isinstance(raw_version, tuple):
        if len(raw_version) != 2:
            raise ValueError("Invalid CUDA runtime response")
        status, raw_version = raw_version
        status_code = getattr(status, "value", status)
        if status_code != 0:
            raise BenchmarkEnvironmentError(
                f"CUDA runtime query failed with status {status_code}"
            )
    if isinstance(raw_version, bool):
        raise ValueError("Invalid CUDA runtime version")
    if isinstance(raw_version, int):
        major = raw_version // 1_000
        minor = (raw_version % 1_000) // 10
        return f"{major}.{minor}"
    if isinstance(raw_version, str) and raw_version:
        return raw_version
    raise ValueError("Invalid CUDA runtime version")


def _optional_string(value: object) -> str | None:
    return value if isinstance(value, str) and value else None
