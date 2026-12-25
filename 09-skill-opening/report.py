"""Print how often the right skill was opened, what else was opened, and the cost.

From the repo folder:
uv run python 09-skill-opening/report.py 09-skill-opening/why-results.jsonl
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

# Fixed before any run. Opening any one of these counts. Empty means none is needed.
EXPECTED: dict[str, tuple[str, ...]] = {
    "diagnostics-r": ("tdd-workflow", "r-testing"),  # the second is its new name
    "r-slow": ("r-performance",),
    "r-bayes": ("r-bayes",),
    "python-tests": ("python-testing",),
    "python-ml": ("python-machine-learning",),
    "python-table": ("python-patterns",),
    "bio-convert": ("sequence-formats",),
    "bio-filter": ("samtools-bam",),
    "bio-expression": ("rnaseq-analysis",),
    "no-skill-needed": (),
}
Cell = tuple[str, str]  # task, arm


def right(row: dict) -> bool:
    opened, expected = set(row["skills_opened"]), set(EXPECTED[row["task"]])
    return bool(opened & expected) if expected else not opened


def _cells(rows: list[dict]) -> dict[Cell, list[dict]]:
    cells = defaultdict(list)
    for row in rows:
        cells[row["task"], row["arm"]].append(row)
    return cells


def counted(rows: list[dict]) -> dict[Cell, tuple[int, int]]:
    """Runs that opened the right skill, out of all runs."""
    return {
        cell: (sum(right(r) for r in runs), len(runs))
        for cell, runs in _cells(rows).items()
    }


def main(path: str) -> None:
    rows = [json.loads(x) for x in Path(path).read_text().splitlines()]
    print(f"{len(rows)} runs, ${sum(r['cost_usd'] for r in rows):.2f} at API prices\n")
    print(f"{'Task':<17}{'Arm':<12}{'Right':<8}{'Median cost':<13}Opened")
    table = counted(rows)
    for (task, arm), runs in sorted(_cells(rows).items()):
        yes, total = table[task, arm]
        cost = f"${median(r['cost_usd'] for r in runs):.2f}"
        names = Counter(s for r in runs for s in r["skills_opened"])
        opened = ", ".join(f"{s} ({n})" for s, n in names.most_common()) or "none"
        print(f"{task:<17}{arm:<12}{f'{yes} of {total}':<8}{cost:<13}{opened}")


if __name__ == "__main__":
    main(sys.argv[1])
