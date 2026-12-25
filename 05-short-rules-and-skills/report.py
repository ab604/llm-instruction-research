"""Print how often each rule was followed, whether the skill was opened, and the cost.

From the repo folder:
uv run python 05-short-rules-and-skills/report.py \
    05-short-rules-and-skills/comparison-results.jsonl
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

ARMS = ("none", "trimmed", "trimmed-skill")
SKILLS = {"diagnostics-python": "python-testing", "diagnostics-r": "tdd-workflow"}
# Chosen before the comparison was run. The first four are the main measures.
MEASURES = {
    "tests_run_first": "Ran tests before writing code",
    "measured_coverage": "Measured coverage",
    "tests_annotated": "Annotated test functions",
    "parametrize_ids": "Named parametrized cases",
    "frame_assertions": "Compared frames with the helper",
    "tests_added": "Added tests",
    "correct": "Code was right (hidden tests)",
}
Cell = tuple[str, str]  # task, arm


def _cells(rows: list[dict]) -> dict[Cell, list[dict]]:
    cells = defaultdict(list)
    for row in rows:
        cells[row["task"], row["arm"]].append(row)
    return cells


def followed(rows: list[dict], measure: str) -> dict[Cell, tuple[int, int]]:
    """Runs that followed a rule, out of those where it came up."""
    out = {}
    for cell, runs in _cells(rows).items():
        came_up = [v for r in runs if (v := r[f"score_{measure}"]) is not None]
        out[cell] = (sum(came_up), len(came_up))
    return out


def opened_right_skill(rows: list[dict]) -> dict[Cell, tuple[int, int]]:
    return {
        (task, arm): (sum(SKILLS[task] in r["skills_opened"] for r in runs), len(runs))
        for (task, arm), runs in _cells(rows).items()
    }


def cost(rows: list[dict]) -> dict[Cell, tuple[float, float, float]]:
    """Median, lowest and highest cost of a run."""
    return {
        cell: (median(c := [r["cost_usd"] for r in runs]), min(c), max(c))
        for cell, runs in _cells(rows).items()
    }


def main(path: str) -> None:
    rows = [json.loads(x) for x in Path(path).read_text().splitlines()]
    print(f"{len(rows)} runs, ${sum(r['cost_usd'] for r in rows):.2f} at API prices")
    counts = {label: followed(rows, m) for m, label in MEASURES.items()}
    counts["Opened the skill for the language"] = opened_right_skill(rows)
    spend = cost(rows)
    for task in SKILLS:
        print(f"\n{task:<36}" + "".join(f"{a:>22}" for a in ARMS))
        for label, table in counts.items():
            pairs = [table.get((task, arm), (0, 0)) for arm in ARMS]
            cells = [f"{y} of {n}" if n else "-" for y, n in pairs]
            print(f"  {label:<34}" + "".join(f"{c:>22}" for c in cells))
        cells = [
            "{:.2f} ({:.2f} to {:.2f})".format(*spend[task, a])
            if (task, a) in spend
            else "-"
            for a in ARMS
        ]
        print(
            f"  {'Cost, USD: median (range)':<34}" + "".join(f"{c:>22}" for c in cells)
        )


if __name__ == "__main__":
    main(sys.argv[1])
