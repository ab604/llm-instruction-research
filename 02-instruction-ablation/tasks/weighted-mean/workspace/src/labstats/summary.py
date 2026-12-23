"""Summaries of measurement tables."""

import polars as pl


def count_by_group(frame: pl.DataFrame, group: str) -> pl.DataFrame:
    """Count rows in each group, sorted by group."""
    return frame.group_by(group).agg(pl.len().alias("n")).sort(group)
