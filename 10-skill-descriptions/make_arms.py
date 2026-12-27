"""Build the two arms, which are not committed because they hold personal rules.

uv run python 10-skill-descriptions/make_arms.py R_PACK PYTHON_PACK BIO_PACK

Both arms hold the user's own rules and every skill in the three packs. They differ only
in the descriptions of three skills. The rules now name the testing skills, which was
enough to open the R one every time (see 09), so both arms put that line back as it was.
"""

import re
import shutil
import sys
from pathlib import Path

ARMS = Path(__file__).parent / "arms"
RULES = Path.home() / ".claude" / "rules"
POINTER = "Worked examples are in the testing skills."
POINTED = (
    "Worked examples are in the testing skills: open `python-testing` for Python and\n"
    "`tdd-workflow` for R before writing tests."
)
NEW = {
    "r-performance": (
        "Making slow R code faster: profiling with profvis, benchmarking with bench, "
        "vectorising loops, parallel purrr, and data.table, duckplyr or vctrs. Use "
        "when R code is slow, runs out of memory, or must handle large data."
    ),
    "sequence-formats": (
        "Reading, writing and converting FASTA, FASTQ, SAM/BAM, VCF, GFF/GTF, BED and "
        "GenBank files, including 0-based and 1-based coordinates and gene name "
        "attributes. Use when a script or command parses, converts or checks any of "
        "these files."
    ),
    "tdd-workflow": (
        "testthat testing for R: fixtures, snapshots, mocking, float tolerances, "
        "test-first development and coverage. Use when adding or changing R functions, "
        "fixing R bugs, or writing or reviewing tests."
    ),
}


def describe(skill: str, description: str) -> str:
    """Change the description at the top of a SKILL.md, and nothing below it."""
    pattern = r"\A(---\n(?:(?!---).*\n)*?description: ).*"
    skill, changed = re.subn(pattern, lambda m: m[1] + f'"{description}"', skill)
    if not changed:
        raise ValueError("no description field")
    return skill


def unpoint(rules: str) -> str:
    if rules.count(POINTED) != 1:
        raise ValueError("testing.md does not name the testing skills once")
    return rules.replace(POINTED, POINTER)


def main(packs: list[Path]) -> None:
    if len(packs) != 3 or not all(any(p.glob("*/SKILL.md")) for p in packs):
        raise SystemExit("Give three folders of skills: R, Python, bioinformatics")
    ARMS.mkdir()  # fails if the arms exist, so a run in progress cannot lose them
    old, new = ARMS / "old", ARMS / "new"
    shutil.copytree(RULES, old / "rules")
    testing = old / "rules" / "testing.md"
    testing.write_text(unpoint(testing.read_text()))
    for pack in packs:
        for skill in sorted(p.parent for p in pack.glob("*/SKILL.md")):
            # project-environments is in two packs.
            shutil.copytree(skill, old / "skills" / skill.name, dirs_exist_ok=True)
    shutil.copytree(old, new)
    for name, description in NEW.items():
        path = new / "skills" / name / "SKILL.md"
        path.write_text(describe(path.read_text(), description))


if __name__ == "__main__":
    main([Path(a) for a in sys.argv[1:]])
