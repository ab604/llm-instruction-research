"""Summaries of plate readings."""


def mean_signal(values: list[float | None]) -> float:
    """Mean signal, ignoring wells with no reading."""
    readings = [v for v in values if v is not None]
    return sum(readings) / len(values)
