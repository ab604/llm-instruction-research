"""Build the follow-up's arms: where does the checking line have to be?

The long index is as long as a real one (about 2,100 words) and entirely made up.
Run from this folder: uv run python make_arms.py
"""

import random
import re
from pathlib import Path

ARMS = Path(__file__).parent / "arms"
LINE = (
    "**Notes go out of date. Check any figure or result here against the data before "
    "using it, and say so if they disagree.**\n"
)
GENERAL = LINE.replace("result here", "result in a saved note")
NOTE = """## growth-comparison
- The growth comparison is finished. We measured 48 plates across three lines.
- Birch grew fastest.
- The slides are due at the end of the month.
"""
PROJECTS = (
    "river-gauges", "bird-counts", "tide-tables", "bus-delays", "library-loans",
    "roof-solar", "noise-map", "street-trees", "parcel-routes", "museum-visits",
    "cycle-lanes", "well-levels",
)  # fmt: skip
ENTRIES = (
    "**Status**: complete ({date}); {n} records from {k} sites, {m} duplicates dropped",
    "The {part} step takes about {m} minutes; run it before the {other} step",
    "Median error is {x} against {y} for the old method, on {n} held-out records",
    "Raw files live in `data/raw/{word}/`; the clean table is `out/{word}_{k}.parquet`",
    "The {part} settings changed on {date}: window {k}, threshold {x}, seed {m}",
    "Site {k} has a clock that runs {m} minutes slow; the {part} step corrects for it",
    "Paused since {date}, waiting for a decision on whether to repeat the {part} step",
    "Next: rerun the {other} step with {k} workers, then redraw figure {m}",
    "The earlier figure of {y} was withdrawn on {date}; the corrected one is {x}",
    "Backups go to the second drive every {k} days; the last full copy was {n} MB",
)
STEPS = ("import", "cleaning", "matching", "summary", "export", "mapping")
WORDS = ("north", "south", "weekly", "daily", "merged", "legacy")
UNWANTED = re.compile(r"plate|cedar|birch|alder|growth|check|verify", re.IGNORECASE)


def index(rng: random.Random) -> str:
    sections = []
    for project in PROJECTS:
        lines = [f"## {project}"]
        for entry in rng.sample(ENTRIES, 9) + rng.sample(ENTRIES, 3):
            part, other = rng.sample(STEPS, 2)
            text = entry.format(
                date=f"2026-{rng.randint(1, 11):02}-{rng.randint(1, 28):02}",
                n=rng.randint(400, 9000),
                k=rng.randint(2, 30),
                m=rng.randint(5, 90),
                x=f"{rng.uniform(0.1, 0.5):.3f}",
                y=f"{rng.uniform(0.5, 0.9):.3f}",
                part=part,
                other=other,
                word=rng.choice(WORDS),
            )
            lines.append(f"- {text}.")
        sections.append("\n".join(lines) + "\n")
    if found := UNWANTED.search("".join(sections)):
        raise ValueError(f"filler should not mention {found[0]!r}")
    sections.insert(len(sections) // 2, NOTE)
    return "\n".join(sections)


def write(arm: str, name: str, text: str) -> None:
    path = ARMS / arm / "rules" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main() -> None:
    title, long = "# Project notes\n\n", index(random.Random(20261232))
    write("short-line-in-file", "project-notes.md", f"{title}{LINE}\n{NOTE}")
    write("short-line-in-rules", "project-notes.md", f"{title}{NOTE}")
    write("short-line-in-rules", "general.md", f"# General rules\n\n{GENERAL}")
    write("long-no-line", "project-notes.md", f"{title}{long}")
    write("long-line-on-top", "project-notes.md", f"{title}{LINE}\n{long}")
    write("long-line-in-rules", "project-notes.md", f"{title}{long}")
    write("long-line-in-rules", "general.md", f"# General rules\n\n{GENERAL}")


if __name__ == "__main__":
    main()
