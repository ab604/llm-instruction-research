"""Build the arms, which are not committed because they hold personal rules.

uv run python 09-skill-opening/make_arms.py R_PACK PYTHON_PACK BIO_PACK

Each pack is a folder of skills. The arms in why.toml start from 05's `trimmed-skill`
arm and change how the R testing skill is presented. `everything` holds the user's own
rules as they are now and every skill in the three packs.
"""

import re
import shutil
import sys
from pathlib import Path

ARMS = Path(__file__).parent / "arms"
BEFORE = Path(__file__).parents[1] / "05-short-rules-and-skills/arms/trimmed-skill"
RULES = Path.home() / ".claude" / "rules"
OLD, NEW = "tdd-workflow", "r-testing"
# The shape of the Python skill's description, which was opened every time.
WORDING = (
    "testthat testing for R packages — fixtures, snapshots, mocking, data frame "
    "expectations, float tolerances, test-first development, and coverage. "
    "Use when writing or reviewing testthat tests."
)
POINTER = "Worked examples are in the testing skills."
POINTED = (
    "Worked examples are in the testing skills: open `python-testing` for Python and "
    f"`{OLD}` for R\nbefore writing tests."
)


def with_field(skill: str, **fields: str) -> str:
    """Change fields at the top of a SKILL.md, and nothing below them."""
    for field, value in fields.items():
        pattern = rf"\A(---\n(?:(?!---).*\n)*?{field}: ).*"
        skill, changed = re.subn(pattern, lambda m, v=value: m[1] + v, skill, count=1)
        if not changed:
            raise ValueError(f"no {field} field")
    return skill


def variant(arm: str, name: str = OLD, description: str = "", rule: str = "") -> None:
    folder = ARMS / arm
    shutil.copytree(BEFORE, folder)
    if name != OLD:
        (folder / "skills" / OLD).rename(folder / "skills" / name)
    skill = folder / "skills" / name / "SKILL.md"
    fields = {"name": name} | ({"description": description} if description else {})
    skill.write_text(with_field(skill.read_text(), **fields))
    if rule:
        testing = folder / "rules" / "testing.md"
        text = testing.read_text()
        if text.count(POINTER) != 1:
            raise ValueError("testing.md does not point to the skills once")
        testing.write_text(text.replace(POINTER, rule))


def everything(packs: list[Path]) -> None:
    folder = ARMS / "everything"
    shutil.copytree(RULES, folder / "rules")
    for pack in packs:
        for skill in sorted(p.parent for p in pack.glob("*/SKILL.md")):
            # project-environments is in two packs.
            shutil.copytree(skill, folder / "skills" / skill.name, dirs_exist_ok=True)


def main(packs: list[Path]) -> None:
    if len(packs) != 3 or not all(any(p.glob("*/SKILL.md")) for p in packs):
        raise SystemExit("Give three folders of skills: R, Python, bioinformatics")
    ARMS.mkdir()  # fails if the arms exist, so a run in progress cannot lose them
    variant("as-is")
    variant("renamed", name=NEW)
    variant("reworded", description=WORDING)
    variant("both", name=NEW, description=WORDING)
    variant("pointed-to", rule=POINTED)
    everything(packs)


if __name__ == "__main__":
    main([Path(a) for a in sys.argv[1:]])
