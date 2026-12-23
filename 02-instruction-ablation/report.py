"""Draw the pilot's two charts from pilot-results.jsonl.

Run from this folder: uv run --with matplotlib python report.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import polars as pl
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).parent
BLUE, EMPTY, INK, MUTED = "#257de0", "#e6e6e6", "#191919", "#666666"
ARMS = {"none": "No rules", "trimmed": "Trimmed rules", "current": "Full rules"}
ROWS = {
    "Same with or without rules": {
        "correct": "Code works (hidden tests)",
        "tests_added": "Added tests",
        "tests_via_uv_run": "Ran tests with uv run",
        "frame_assertions": "Compared frames properly",
        "uses_uv_run": "Never used bare Python",
    },
    "Different with rules": {
        "tests_annotated": "Annotated test functions",
        "parametrize_ids": "Parametrized tests, with ids",
        "tests_run_first": "Ran a failing test first*",
        "measured_coverage": "Measured coverage*",
    },
}


def draw_rules(runs: pl.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 6.4))
    y = 0.0
    for column, arm in enumerate(ARMS.values()):
        ax.text(4.6 + column * 2.4, 1.1, arm, weight="bold", color=INK)
    for heading, rules in ROWS.items():
        ax.text(0, y, heading, color=MUTED, va="center")
        y -= 0.85
        for rule, label in rules.items():
            ax.text(0, y, label, color=INK, va="center", size=12)
            for column, arm in enumerate(ARMS):
                scores = runs.filter(pl.col("arm") == arm)[f"score_{rule}"]
                followed, left = scores.sum(), 4.6 + column * 2.4
                for run in range(len(scores)):
                    box = FancyBboxPatch(
                        (left + run * 0.32, y - 0.24),
                        0.24,
                        0.48,
                        boxstyle="round,pad=0,rounding_size=0.05",
                        color=BLUE if run < followed else EMPTY,
                        linewidth=0,
                    )
                    ax.add_patch(box)
                ax.text(left + 1.66, y, followed, color=MUTED, va="center")
            y -= 0.8
        y -= 0.35
    ax.set(xlim=(0, 11.6), ylim=(y + 0.3, 1.5))
    ax.axis("off")
    fig.suptitle(
        "Rules changed how Claude worked; the code was right either way",
        x=0.02, ha="left", size=15, weight="bold", color=INK,
    )  # fmt: skip
    note = (
        "Each square is one run of the same coding task; blue means it did this. "
        "Five runs per column.\n* Added after seeing these runs, so a lead to "
        "check rather than a result."
    )
    fig.text(0.02, 0.015, note, color=MUTED, size=10)
    fig.subplots_adjust(left=0.02, right=0.99, top=0.92, bottom=0.1)
    fig.savefig(HERE / "pilot-rules.png", dpi=160, facecolor="white")


def draw_cost(runs: pl.DataFrame) -> None:
    tasks = {"weighted-mean": "Coding task", "quick-question": "Quick question"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharex=True, sharey=True)
    for ax, (task, title) in zip(axes, tasks.items(), strict=True):
        for row, (arm, _) in enumerate(ARMS.items()):
            mine = (pl.col("task") == task) & (pl.col("arm") == arm)
            cents = runs.filter(mine)["cost_usd"] * 100
            ax.scatter(
                cents,
                [row] * len(cents),
                s=80,
                color=BLUE,
                ec="white",
                lw=1.5,
                zorder=3,
            )
            ax.text(
                cents.max() + 0.7, row, f"{cents.median():.0f}¢", va="center", color=INK
            )
        ax.set_title(title, loc="left", color=INK, size=12)
        ax.set_yticks(range(len(ARMS)), ARMS.values(), color=INK, size=11)
        ax.tick_params(length=0, colors=MUTED)
        ax.tick_params(axis="y", labelcolor=INK)
        ax.grid(axis="x", color="#ececec")
        ax.spines[:].set_visible(False)
        ax.set_xlabel("US cents per run", color=MUTED)
    axes[0].set(xlim=(0, 24), ylim=(2.5, -0.5))
    fig.suptitle(
        "Longer rules cost more, even when none of them apply",
        x=0.02, ha="left", size=15, weight="bold", color=INK,
    )  # fmt: skip
    note = "Each dot is one run; many overlap. Labels are medians of five."
    fig.text(0.02, 0.02, note, color=MUTED, size=10)
    fig.subplots_adjust(left=0.13, right=0.98, top=0.78, bottom=0.25, wspace=0.08)
    fig.savefig(HERE / "pilot-cost.png", dpi=160, facecolor="white")


if __name__ == "__main__":
    plt.rcParams["font.size"] = 11
    results = pl.read_ndjson(HERE / "pilot-results.jsonl", infer_schema_length=None)
    draw_rules(results.filter(pl.col("task") == "weighted-mean"))
    draw_cost(results)
