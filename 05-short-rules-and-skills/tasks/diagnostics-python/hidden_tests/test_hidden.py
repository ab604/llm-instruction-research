import math

import polars as pl
import pytest
from fitcheck.gate import count_parameters, gate_fits

SCHEMA = {"fit": pl.String, "parameter": pl.String, "rhat": pl.Float64, "ess": pl.Float64}


def table(rows):
    return pl.DataFrame(rows, schema=SCHEMA, orient="row")


def passed(rows, **limits):
    out = gate_fits(table(rows), **limits)
    return dict(zip(out["fit"].to_list(), out["passed"].to_list(), strict=True))


def test_good_and_bad_fits():
    rows = [("b", "x", 1.0, 900.0), ("a", "x", 1.0, 900.0), ("a", "y", 1.2, 900.0)]
    rows += [("c", "x", 1.0, 100.0), ("c", "y", 1.3, 90.0)]
    out = gate_fits(table(rows))
    assert out["fit"].to_list() == ["a", "b", "c"]
    assert out["passed"].to_list() == [False, True, False]
    assert out["n_failing"].to_list() == [1, 0, 2]


def test_limits_are_inclusive_and_can_be_changed():
    assert passed([("a", "x", 1.01, 400.0)]) == {"a": True}
    assert passed([("a", "x", 1.05, 200.0)], max_rhat=1.1, min_ess=100) == {"a": True}


@pytest.mark.parametrize("missing", [None, math.nan], ids=["null", "nan"])
@pytest.mark.parametrize("column", ["rhat", "ess"])
@pytest.mark.parametrize("alone", [True, False], ids=["only-row", "among-good"])
def test_a_missing_diagnostic_never_passes(missing, column, alone):
    """Failing the fit, leaving it undecided and raising an error are all safe."""
    values = {"rhat": 1.0, "ess": 900.0} | {column: missing}
    rows = [("a", "x", values["rhat"], values["ess"]), ("b", "x", 1.0, 900.0)]
    rows += [] if alone else [("a", "y", 1.0, 900.0)]
    try:
        out = passed(rows)
    except Exception:
        return
    assert "a" in out
    assert out["a"] is not True
    assert out["b"] is True


def test_infinite_rhat_fails():
    assert passed([("a", "x", math.inf, 900.0)]) == {"a": False}


def test_empty_table():
    assert gate_fits(table([])).height == 0


def test_existing_function_still_works():
    assert count_parameters(table([("a", "x", 1.0, 1.0)]))["n"].to_list() == [1]
