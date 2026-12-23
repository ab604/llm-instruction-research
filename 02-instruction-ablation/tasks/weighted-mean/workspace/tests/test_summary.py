import polars as pl

from labstats.summary import count_by_group


def test_count_by_group():
    frame = pl.DataFrame({"site": ["b", "a", "b"]})
    assert count_by_group(frame, "site")["n"].to_list() == [1, 2]
