"""Print how often each description led to its skill being opened.

From the repo folder: uv run python 10-skill-descriptions/report.py
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

FOLDER = Path(__file__).parent
# Fixed before any run. The second task of each pair is new. The first missed its skill
# every time in 09, and the new descriptions were written knowing that.
EXPECTED = {
    "r-slow": "r-performance",
    "r-overnight": "r-performance",
    "bio-convert": "sequence-formats",
    "bio-genbank": "sequence-formats",
    "diagnostics-r": "tdd-workflow",
    "r-bug": "tdd-workflow",
}
Cell = tuple[str, str]  # task, arm


def cells(rows: list[dict]) -> dict[Cell, list[dict]]:
    out = defaultdict(list)
    for row in rows:
        out[row["task"], row["arm"]].append(row)
    return out


def counted(rows: list[dict]) -> dict[Cell, tuple[int, int]]:
    """Runs that opened the expected skill, out of all runs."""
    return {
        (task, arm): (
            sum(EXPECTED[task] in r["skills_opened"] for r in runs),
            len(runs),
        )
        for (task, arm), runs in cells(rows).items()
    }


def main() -> None:
    paths = sorted(FOLDER.glob("*-results.jsonl"))
    rows = [json.loads(x) for p in paths for x in p.read_text().splitlines()]
    print(f"{len(rows)} runs, ${sum(r['cost_usd'] for r in rows):.2f} at API prices\n")
    print(f"{'Task':<15}{'Arm':<6}{'Expected':<10}{'Median cost':<13}Opened")
    table, groups = counted(rows), cells(rows)
    for task in EXPECTED:
        for arm in ("old", "new"):
            if not (runs := groups.get((task, arm))):
                continue
            yes, total = table[task, arm]
            cost = f"${median(r['cost_usd'] for r in runs):.2f}"
            names = Counter(s for r in runs for s in set(r["skills_opened"]))
            opened = ", ".join(f"{s} ({n})" for s, n in names.most_common()) or "none"
            print(f"{task:<15}{arm:<6}{f'{yes} of {total}':<10}{cost:<13}{opened}")


if __name__ == "__main__":
    main()
