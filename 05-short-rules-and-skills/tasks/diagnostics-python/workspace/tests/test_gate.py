import polars as pl

from fitcheck.gate import count_parameters


def test_count_parameters():
    diagnostics = pl.DataFrame({"fit": ["b", "a", "b"]})
    assert count_parameters(diagnostics)["n"].to_list() == [1, 2]
