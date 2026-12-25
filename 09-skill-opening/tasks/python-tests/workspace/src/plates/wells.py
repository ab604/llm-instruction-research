"""Turn raw plate readings into values that can be compared between plates."""

import polars as pl


def subtract_blank(readings: pl.DataFrame) -> pl.DataFrame:
    """Take each plate's mean blank away from all its readings.

    Needs the columns plate, kind ("blank" or "sample") and signal.
    """
    blank = (
        readings.filter(pl.col("kind") == "blank")
        .group_by("plate")
        .agg(pl.col("signal").mean().alias("blank"))
    )
    return (
        readings.join(blank, on="plate", how="left")
        .with_columns((pl.col("signal") - pl.col("blank")).alias("signal"))
        .drop("blank")
    )


def percent_of_control(signal: float, control: float) -> float:
    """Signal as a percentage of the control."""
    if control == 0:
        raise ValueError("control is zero")
    return 100 * signal / control
