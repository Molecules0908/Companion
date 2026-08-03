import pytest

from benchmarks.statistics import (
    average,
    calculate_rtf,
    classify_realtime,
    percentile50,
    percentile95,
)


def test_average_calculates_arithmetic_mean() -> None:
    assert average([10.0, 20.0, 30.0]) == pytest.approx(20.0)


def test_average_rejects_empty_values() -> None:
    with pytest.raises(ValueError, match="at least one value"):
        average([])


@pytest.mark.parametrize("value", [-0.1, float("nan"), float("inf")])
def test_statistics_reject_invalid_measurements(value: float) -> None:
    with pytest.raises(ValueError, match="finite non-negative"):
        average([value])


def test_percentile50_returns_middle_value_for_odd_sample() -> None:
    assert percentile50([30.0, 10.0, 20.0]) == pytest.approx(20.0)


def test_percentile50_averages_middle_values_for_even_sample() -> None:
    assert percentile50([40.0, 10.0, 30.0, 20.0]) == pytest.approx(25.0)


def test_percentile95_uses_nearest_rank() -> None:
    values = [float(value) for value in range(1, 21)]

    assert percentile95(values) == pytest.approx(19.0)


def test_percentile95_is_maximum_for_five_samples() -> None:
    assert percentile95([3.0, 5.0, 1.0, 4.0, 2.0]) == pytest.approx(5.0)


@pytest.mark.parametrize("function", [percentile50, percentile95])
def test_percentiles_reject_empty_values(function) -> None:
    with pytest.raises(ValueError, match="at least one value"):
        function([])


def test_calculate_rtf_uses_seconds() -> None:
    assert calculate_rtf(0.12, 10.0) == pytest.approx(0.012)


@pytest.mark.parametrize("inference_seconds", [-0.1, float("nan"), float("inf")])
def test_calculate_rtf_rejects_invalid_inference_duration(
    inference_seconds: float,
) -> None:
    with pytest.raises(ValueError, match="finite non-negative"):
        calculate_rtf(inference_seconds, 10.0)


@pytest.mark.parametrize(
    "audio_seconds",
    [0.0, -1.0, float("nan"), float("inf")],
)
def test_calculate_rtf_rejects_non_positive_audio_duration(
    audio_seconds: float,
) -> None:
    with pytest.raises(ValueError, match="Audio duration must be positive"):
        calculate_rtf(0.12, audio_seconds)


@pytest.mark.parametrize(
    ("rtf", "expected"),
    [
        (0.0, "companion_ready"),
        (0.0999, "companion_ready"),
        (0.1, "excellent"),
        (0.1999, "excellent"),
        (0.2, "realtime"),
        (0.9999, "realtime"),
        (1.0, "not_realtime"),
        (2.0, "not_realtime"),
    ],
)
def test_classify_realtime_uses_strict_thresholds(
    rtf: float,
    expected: str,
) -> None:
    assert classify_realtime(rtf) == expected


@pytest.mark.parametrize("rtf", [-0.1, float("nan"), float("inf")])
def test_classify_realtime_rejects_invalid_rtf(rtf: float) -> None:
    with pytest.raises(ValueError, match="finite non-negative"):
        classify_realtime(rtf)
