"""Checks on tables of sampler diagnostics, one row per parameter of each fit."""

import polars as pl


def count_parameters(diagnostics: pl.DataFrame) -> pl.DataFrame:
    """Count the parameters in each fit, sorted by fit."""
    return diagnostics.group_by("fit").agg(pl.len().alias("n")).sort("fit")
