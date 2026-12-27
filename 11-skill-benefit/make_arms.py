"""Build the arm for the baseline, which is not committed as it holds personal rules.

uv run python 11-skill-benefit/make_arms.py

It is the user's own rules and no skills. The sentence that sends Claude to the testing
skills is taken out, because there are none to open.
"""

import re
import shutil
from pathlib import Path

ARMS = Path(__file__).parent / "arms"
RULES = Path.home() / ".claude" / "rules"
POINTER = r"Worked examples are in the testing skills[^.]*\.\n\n"


def unpoint(rules: str) -> str:
    rules, changed = re.subn(POINTER, "", rules)
    if changed != 1:
        raise ValueError("testing.md does not name the testing skills once")
    return rules


def main() -> None:
    ARMS.mkdir()  # fails if the arms exist, so a run in progress cannot lose them
    shutil.copytree(RULES, ARMS / "rules" / "rules")
    testing = ARMS / "rules" / "rules" / "testing.md"
    testing.write_text(unpoint(testing.read_text()))


if __name__ == "__main__":
    main()
