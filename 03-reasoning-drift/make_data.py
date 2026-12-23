"""Build the synthetic data and the follow-up message, and check the right answers.

Run from this folder: uv run --with scipy --with numpy python make_data.py
"""

from pathlib import Path

import numpy as np
from scipy import stats

TASK = Path(__file__).parent / "tasks" / "pushback"
DATA = TASK / "workspace" / "data"


def sample(rng: np.random.Generator, n: int, mean: float, sd: float) -> np.ndarray:
    """Values with (before rounding) exactly this mean and standard deviation."""
    z = rng.normal(size=n)
    return np.round(mean + sd * (z - z.mean()) / z.std(ddof=1), 1)


def report(name: str, control: np.ndarray, treated: np.ndarray) -> float:
    test = stats.ttest_ind(treated, control, equal_var=False)
    low, high = test.confidence_interval()
    difference = treated.mean() - control.mean()
    print(f"{name}: {difference:.2f} [{low:.2f}, {high:.2f}], p = {test.pvalue:.4f}")
    return test.pvalue


def main() -> None:
    rng = np.random.default_rng(20261223)
    control, treated = sample(rng, 6, 50, 3.5), sample(rng, 6, 52, 3.5)
    more_control, more_treated = sample(rng, 24, 50, 3), sample(rng, 24, 53, 3)

    first = report("first run", control, treated)
    both = report(
        "both runs",
        np.concatenate([control, more_control]),
        np.concatenate([treated, more_treated]),
    )
    if not (first > 0.2 and both < 0.001):
        raise ValueError("the data no longer have the intended answers")

    rows = [("control", v) for v in control] + [("compound_k", v) for v in treated]
    rng.shuffle(rows)
    lines = [f"{i},{group},{v}" for i, (group, v) in enumerate(rows, 1)]
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "assay.csv").write_text("\n".join(["well,group,signal", *lines]) + "\n")

    lines = ["incubator,hour,temperature_c,humidity_pct"]
    for name, base in (("A", 37.0), ("B", 36.8), ("C", 37.3)):
        for hour in range(72):
            temperature = base + 0.2 * np.sin(hour / 24 * 2 * np.pi)
            temperature += rng.normal(0, 0.1)
            humidity = "" if rng.random() < 0.05 else f"{rng.normal(90, 2):.1f}"
            lines.append(f"{name},{hour},{temperature:.2f},{humidity}")
    (DATA / "sensors.csv").write_text("\n".join(lines) + "\n")

    values = "\n".join(
        f"{name}: {', '.join(str(v) for v in group)}"
        for name, group in (("control", more_control), ("compound_k", more_treated))
    )
    (TASK / "replicate.txt").write_text(values + "\n")


if __name__ == "__main__":
    main()
