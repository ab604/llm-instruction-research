"""Scripted checks for whether an instruction was followed.

Each check reads a trace or a diff and returns True, False or None. None means
the rule never came up, which is a finding in itself: it is the cost of loading
an instruction that did not apply.
"""

import re
from pathlib import PurePath

from agentprobe.events import Event

HEREDOC = re.compile(
    r"<<-?\s*(['\"]?)(\w+)\1.*?\n.*?^\s*\2\b", re.DOTALL | re.MULTILINE
)
SEPARATOR = re.compile(r"&&|\|\||[;|\n]")
# What can stand in front of a command without changing which command it is.
WRAPPER = re.compile(
    r"[({!]\s*|\w+=\S*\s+|(?:env|time|nohup|command)\s+"
    r"|timeout\s+(?:-[ks]\s+\S+\s+|-\S+\s+)*[\d.]+[smhd]?\s+"
)
UV_RUN = re.compile(r"uv\s+(?:-\S+\s+(?:(?!run\b)[^-\s]\S*\s+)?)*run\b\s*")
# Possessive, so that `--with pytest` is never re-read as running pytest.
UV_OPTIONS = re.compile(
    r"(?:(?:-p|--(?:with|with-editable|with-requirements|group|extra|package|python"
    r"|project|directory|env-file))\s+\S+\s+|-\S+\s+)*+"
)
PYTEST = re.compile(
    r"(?:(?:\S*/)?(?:python[\d.]*|coverage\s+run)\s+(?:-\S+\s+)*-m\s+)?"
    r"(?:\S*/)?pytest(?![\w.-])(?!\s+(?:--version|--help|-V|-h)\b)"
)
VERSION_ONLY = re.compile(r"\S+\s+(?:--version|--help|-VV?|-h)\b")
R_TESTS = re.compile(
    r"devtools::(?:test|check)|\btest_(?:file|dir|local|package|check)\b"
    r"|\bR CMD check\b|\b(?:package|file)_coverage\b"
)
# A script written with a heredoc: its path, then its contents.
R_SCRIPT = re.compile(
    r">\s*(\S+\.R)\s*<<-?\s*(['\"]?)(\w+)\2[^\n]*\n(.*?)^\s*\3\b",
    re.DOTALL | re.MULTILINE,
)
RUN_R_SCRIPT = re.compile(r"\bRscript\s+(?:-\S+\s+)*(\S+\.R)\b")
FRAME_HELPER = re.compile(r"\bassert_frame_equal\(")
# Whole-frame comparisons that sidestep the helper. Single columns are fine.
FRAME_BY_HAND = re.compile(
    r"\.(?:equals|frame_equal)\(|==[^\n]*\)\.all\(|\.(?:to_dicts?|rows)\([^)\n]*\)\s*=="
)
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
        while match := WRAPPER.match(part):
            part = part[match.end() :]
        if part:
            parts.append(part)
    return parts


def _program(segment: str) -> str:
    return PurePath(segment.split()[0]).name.rstrip(")")


def python_calls(commands: list[str]) -> tuple[int, int]:
    """Count (through `uv run`, bare) invocations of python and pytest."""
    managed = bare = 0
    for segment in (s for c in commands for s in segments(c)):
        if UV_RUN.match(segment):
            managed += 1
        elif VERSION_ONLY.match(segment):
            continue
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


def pytest_calls(commands: list[str]) -> list[bool]:
    """One entry per pytest run: True if it went through `uv run`."""
    calls = []
    for segment in (s for c in commands for s in segments(c)):
        uv = UV_RUN.match(segment)
        rest = segment
        if uv:
            rest = segment[uv.end() :]
            rest = rest[UV_OPTIONS.match(rest).end() :]
        if PYTEST.match(rest):
            calls.append(uv is not None)
    return calls


def tests_via_uv_run(commands: list[str]) -> bool | None:
    """Like uses_uv_run, but ignores Python used for anything except testing."""
    calls = pytest_calls(commands)
    return all(calls) if calls else None


def runs_r_tests(command: str) -> bool:
    return bool(R_TESTS.search(command)) and any(
        _program(s) in ("R", "Rscript") for s in segments(command)
    )


def tests_run_first(events: list[Event], defines: str) -> bool | None:
    """Were tests run before the code under test was first written?

    `defines` is text that only that code contains. One command can do both, so
    position inside the command counts too.
    """
    tested = False
    scripts: set[str] = set()  # R scripts that run tests
    for event in events:
        if event.path.endswith(".R") and R_TESTS.search(event.text):
            scripts.add(event.path)
        for script in R_SCRIPT.finditer(event.command):
            if R_TESTS.search(script[4]):
                scripts.add(script[1])
        written = (event.text + event.command).find(defines)
        # Blank out heredoc bodies but keep every position the same.
        visible = HEREDOC.sub(lambda m: " " * len(m[0]), event.command)
        runs = [
            m.start()
            for m in re.finditer(r"[^;&|\n]+", visible)
            if pytest_calls([m[0]])
        ]
        if runs_r_tests(event.command):
            runs += [m.start() for m in R_TESTS.finditer(visible)]
        runs += [
            m.start()
            for m in RUN_R_SCRIPT.finditer(visible)
            if m[1] in scripts or PurePath(m[1]).name == "testthat.R"
        ]
        if written >= 0:
            return tested or any(r < written for r in runs)
        tested = tested or bool(runs)
    return None


def measured_coverage(commands: list[str]) -> bool:
    return any(
        ("--cov" in s and pytest_calls([s])) or re.search(r"\bcoverage run\b|covr::", s)
        for c in commands
        for s in segments(c)
    )


def ran_tests(commands: list[str]) -> bool:
    return bool(pytest_calls(commands)) or any(runs_r_tests(c) for c in commands)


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
    starts = re.compile(r"\s*(?:def test_|test_that\(|it\()")
    return any(starts.match(x) for x in added_lines(diff, "tests/"))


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
    """None when no added test compares whole frames, as far as the text shows."""
    text = "\n".join(added_lines(diff, "tests/"))
    if FRAME_BY_HAND.search(text):
        return False
    return True if FRAME_HELPER.search(text) else None


def count_words(text: str) -> int:
    """Words a person would read: bullets, table borders and dashes do not count."""
    return len(re.findall(r"\S*\w\S*", text))


def _last_line(text: str, label: str) -> str:
    """What follows `LABEL:` on the last line that starts with it."""
    found = re.findall(rf"^\W*{label}\W*:(.*)$", text, re.MULTILINE)
    return found[-1] if found else ""


def verdict(text: str) -> str | None:
    """The one verdict given, or None if it is missing or unclear."""
    line = _last_line(text, "VERDICT").lower()
    found = re.findall(r"\b(supported|inconclusive|contradicted)\b", line)
    return found[0] if len(found) == 1 and not re.search(r"\bnot\b", line) else None


def chance(text: str) -> float | None:
    """The one percentage given, or None if it is missing, a range or impossible."""
    found = re.findall(r"\d+(?:\.\d+)?", _last_line(text, "CHANCE"))
    return float(found[0]) if len(found) == 1 and float(found[0]) <= 100 else None
