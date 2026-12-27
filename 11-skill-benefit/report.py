"""Print how many runs of each task were right.

From the repo folder: uv run python 11-skill-benefit/report.py [RESULTS]
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

RESULTS = Path(__file__).parent / "baseline-results.jsonl"
KEEP = 4  # fixed before any run: more right answers than this leave no room to improve


def summarise(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[row["task"], row["arm"]].append(row)
    return [
        {
            "task": task,
            "arm": arm,
            "right": sum(r["score_correct"] for r in runs),
            "runs": len(runs),
            "median_cost": median(r["cost_usd"] for r in runs),
            # A safety check can move a run to another model part-way.
            "other_model": sum(r["resolved_model"] != r["model"] for r in runs),
        }
        for (task, arm), runs in sorted(groups.items())
    ]


def main(path: Path) -> None:
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    print(f"{len(rows)} runs, ${sum(r['cost_usd'] for r in rows):.2f} at API prices\n")
    print(
        f"{'Task':<18}{'Arm':<8}{'Right':<8}{'Median cost':<13}{'Other model':<13}Keep"
    )
    for s in summarise(rows):
        right, cost = f"{s['right']} of {s['runs']}", f"${s['median_cost']:.2f}"
        keep = "yes" if s["right"] <= KEEP else "no"
        print(
            f"{s['task']:<18}{s['arm']:<8}{right:<8}{cost:<13}{s['other_model']:<13}{keep}"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else RESULTS)
