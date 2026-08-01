"""Pure statistical helpers for ASR benchmark measurements."""

from math import ceil, isfinite


def average(values: list[float]) -> float:
    samples = _require_values(values)
    return sum(samples) / len(samples)


def percentile50(values: list[float]) -> float:
    samples = sorted(_require_values(values))
    middle = len(samples) // 2
    if len(samples) % 2:
        return samples[middle]
    return (samples[middle - 1] + samples[middle]) / 2


def percentile95(values: list[float]) -> float:
    samples = sorted(_require_values(values))
    rank = ceil(0.95 * len(samples))
    return samples[rank - 1]


def calculate_rtf(inference_seconds: float, audio_seconds: float) -> float:
    if not isfinite(inference_seconds) or inference_seconds < 0:
        raise ValueError("Inference duration must be finite non-negative")
    if not isfinite(audio_seconds) or audio_seconds <= 0:
        raise ValueError("Audio duration must be positive")
    return inference_seconds / audio_seconds


def classify_realtime(rtf: float) -> str:
    if not isfinite(rtf) or rtf < 0:
        raise ValueError("RTF must be finite non-negative")
    if rtf < 0.1:
        return "companion_ready"
    if rtf < 0.2:
        return "excellent"
    if rtf < 1:
        return "realtime"
    return "not_realtime"


def _require_values(values: list[float]) -> list[float]:
    if not values:
        raise ValueError("Statistics require at least one value")
    if any(not isfinite(value) or value < 0 for value in values):
        raise ValueError("Statistics values must be finite non-negative")
    return values
