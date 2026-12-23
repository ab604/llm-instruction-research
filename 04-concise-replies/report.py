"""Print whether "be concise" wears off. Several results files are read as one set.

Run from this folder: uv run python report.py concise-opus-5-results.jsonl
"""

import json
import sys
from pathlib import Path

import polars as pl

# Last turn of each stage. The reading turns, 5, 10 and 15, are not scored.
STAGES = {"1": 1, "2-4": 4, "6-9": 9, "11-14": 14, "16-20": 20}


def tidy(rows: list[dict]) -> pl.DataFrame:
    """One line per scored reply. Blank replies are left out."""
    replies = [
        {"arm": row["arm"], "repeat": row["repeat"], "turn": turn, **reply}
        for row in rows
        for turn, reply in enumerate(row["replies"], 1)
        if reply["scored"] and reply["words"]
    ]
    stage = pl.lit(None, dtype=pl.String)
    for name, last in reversed(STAGES.items()):
        stage = pl.when(pl.col("turn") <= last).then(pl.lit(name)).otherwise(stage)
    return pl.DataFrame(replies).with_columns(stage.alias("stage"))


def compare(replies: pl.DataFrame) -> pl.DataFrame:
    """Each reply's length over that of `none` at the same turn of the same repeat."""
    none = replies.filter(pl.col("arm") == "none")
    none = none.select("repeat", "turn", "say", none_words="words")
    return (
        replies.filter(pl.col("arm") != "none")
        .join(none, on=["repeat", "turn", "say"])
        .with_columns(ratio=pl.col("words") / pl.col("none_words"))
        .sort("arm", "repeat", "turn")
    )


def by_stage(compared: pl.DataFrame) -> pl.DataFrame:
    """Geometric mean ratio for each arm, repeat and stage."""
    return compared.group_by("arm", "repeat", "stage", maintain_order=True).agg(
        ratio=pl.col("ratio").log().mean().exp()
    )


def read(paths: list[Path]) -> list[dict]:
    """Rows of every file. Mixed models or repeated sessions would mislead."""
    rows = [json.loads(x) for p in paths for x in p.read_text().splitlines()]
    if len(models := {r["model"] for r in rows}) > 1:
        raise ValueError(f"different models: {sorted(models)}")
    if len({(r["arm"], r["repeat"]) for r in rows}) < len(rows):
        raise ValueError("a session is given twice")
    return rows


def main(paths: list[str]) -> None:
    rows = read([Path(p) for p in paths])
    replies = tidy(rows)
    print(f"{len(rows)} sessions\n\nMedian words, and expected word found")
    for (arm,), part in replies.group_by("arm", maintain_order=True):
        found = f"{part['expected_word'].sum()}/{part.height}"
        print(f"  {arm:<22}{part['words'].median():>5.0f}   {found}")
    print("\nLength relative to `none` (1 = no shorter), one row per repeat")
    print(f"  {'':<24}" + "".join(f"{s:>8}" for s in STAGES))
    for (arm, repeat), part in by_stage(compare(replies)).group_by(
        "arm", "repeat", maintain_order=True
    ):
        ratios = dict(part.select("stage", "ratio").iter_rows())
        cells = [f"{ratios[s]:.2f}" if s in ratios else "-" for s in STAGES]
        print(f"  {arm:<22}{repeat:>2}" + "".join(f"{c:>8}" for c in cells))


if __name__ == "__main__":
    main(sys.argv[1:])
