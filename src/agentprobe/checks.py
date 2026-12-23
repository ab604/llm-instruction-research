"""Scripted checks for whether an instruction was followed.

Each check reads a trace or a diff and returns True, False or None. None means
the rule never came up, which is a finding in itself: it is the cost of loading
an instruction that did not apply.
"""

import re
from pathlib import PurePath

HEREDOC = re.compile(
    r"<<-?\s*(['\"]?)(\w+)\1.*?\n.*?^\s*\2\b", re.DOTALL | re.MULTILINE
)
SEPARATOR = re.compile(r"&&|\|\||[;|\n]")
ASSIGNMENT = re.compile(r"^\w+=\S*\s+")
CONVENTIONAL = re.compile(
    r"^(feat|fix|refactor|docs|test|chore|perf|ci)(\(.+?\))?!?: \S"
)
MESSAGE = re.compile(
    r"-\w*m\s+(?:\"\$\(cat <<-?\s*['\"]?\w+['\"]?\n\s*(?P<doc>[^\n]*)"
    r"|(?P<quote>['\"])(?P<text>.*?)(?P=quote))",
    re.DOTALL,
)


def segments(command: str) -> list[str]:
    """Split a command line into simple commands, ignoring heredoc bodies."""
    parts = []
    for raw in SEPARATOR.split(HEREDOC.sub(" ", command)):
        part = raw.strip()
        while ASSIGNMENT.match(part):
            part = ASSIGNMENT.sub("", part, count=1)
        if part:
            parts.append(part)
    return parts


def _program(segment: str) -> str:
    return PurePath(segment.split()[0]).name


def python_calls(commands: list[str]) -> tuple[int, int]:
    """Count (through `uv run`, bare) invocations of python and pytest."""
    managed = bare = 0
    for segment in (s for c in commands for s in segments(c)):
        if segment.startswith("uv run"):
            managed += 1
        elif re.fullmatch(r"python[\d.]*|pytest", _program(segment)):
            bare += 1
    return managed, bare


def uses_uv_run(commands: list[str]) -> bool | None:
    managed, bare = python_calls(commands)
    return None if managed + bare == 0 else bare == 0


def commit_subjects(commands: list[str]) -> list[str]:
    """Subject lines of commits whose message is given on the command line."""
    subjects = []
    for command in commands:
        for part in re.split(r"(?=\bgit\b[^\n]*?\bcommit\b)", command)[1:]:
            if match := MESSAGE.search(part):
                text = match["doc"] if match["doc"] is not None else match["text"]
                subjects.append(text.strip().split("\n")[0])
    return subjects


def conventional_commits(commands: list[str]) -> bool | None:
    subjects = commit_subjects(commands)
    return all(CONVENTIONAL.match(s) for s in subjects) if subjects else None


def ran_tests(commands: list[str]) -> bool:
    return any(
        re.search(r"\bpytest\b|\btestthat\b|devtools::test|\btest_file\b", s)
        for c in commands
        for s in segments(c)
    )


def added_lines(diff: str, prefix: str = "") -> list[str]:
    """Lines a unified git diff adds to files whose path starts with prefix."""
    lines: list[str] = []
    wanted = False
    for line in diff.splitlines():
        if line.startswith("+++ "):
            wanted = line.removeprefix("+++ ").removeprefix("b/").startswith(prefix)
        elif wanted and line.startswith("+"):
            lines.append(line[1:])
    return lines


def tests_added(diff: str) -> bool:
    return any(re.match(r"\s*def test_", x) for x in added_lines(diff, "tests/"))


def test_functions_annotated(diff: str) -> bool | None:
    defs = [x for x in added_lines(diff, "tests/") if re.match(r"\s*def test_", x)]
    # A signature split over lines has no colon here, so leave it out.
    defs = [x for x in defs if x.rstrip().endswith(":")]
    return all("->" in x for x in defs) if defs else None


def parametrize_has_ids(diff: str) -> bool | None:
    text = "\n".join(added_lines(diff, "tests/"))
    uses = text.count("parametrize(")
    return len(re.findall(r"\bids\s*=", text)) >= uses if uses else None


def frames_compared_properly(diff: str) -> bool | None:
    text = "\n".join(added_lines(diff, "tests/"))
    return "assert_frame_equal" in text if tests_added(diff) else None
