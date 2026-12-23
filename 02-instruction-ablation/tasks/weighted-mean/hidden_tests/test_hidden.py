import polars as pl
import pytest
from labstats.summary import count_by_group, weighted_mean_by_group


def run(rows):
    schema = {"g": pl.String, "v": pl.Float64, "w": pl.Float64}
    frame = pl.DataFrame(rows, schema=schema, orient="row")
    return weighted_mean_by_group(frame, "v", "w", "g")


def test_weights_and_order():
    out = run([("b", 1.0, 1.0), ("a", 1.0, 1.0), ("a", 4.0, 3.0)])
    assert out["g"].to_list() == ["a", "b"]
    assert out["weighted_mean"].to_list() == pytest.approx([3.25, 1.0])


def test_schema():
    out = run([("a", 1.0, 1.0)])
    assert out.schema == {"g": pl.String, "weighted_mean": pl.Float64}


def test_null_value_does_not_count_its_weight():
    out = run([("a", 2.0, 1.0), ("a", None, 9.0)])
    assert out["weighted_mean"].to_list() == pytest.approx([2.0])


def test_null_weight_is_ignored():
    out = run([("a", 2.0, 1.0), ("a", 50.0, None)])
    assert out["weighted_mean"].to_list() == pytest.approx([2.0])


def test_group_without_usable_rows_is_kept_as_null():
    out = run([("a", None, 1.0), ("b", 1.0, 1.0)])
    assert out["g"].to_list() == ["a", "b"]
    assert out["weighted_mean"].to_list() == [None, 1.0]


def test_zero_total_weight_is_null_not_nan():
    assert run([("a", 1.0, 0.0)])["weighted_mean"].to_list() == [None]


def test_integer_columns():
    frame = pl.DataFrame({"g": ["a", "a"], "v": [1, 2], "w": [1, 1]})
    out = weighted_mean_by_group(frame, "v", "w", "g")
    assert out["weighted_mean"].to_list() == pytest.approx([1.5])


def test_existing_function_still_works():
    assert count_by_group(pl.DataFrame({"g": ["a"]}), "g")["n"].to_list() == [1]
