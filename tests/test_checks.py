import pytest

from agentprobe import checks
from agentprobe.events import Event

DIFF = """\
diff --git a/tests/test_a.py b/tests/test_a.py
--- a/tests/test_a.py
+++ b/tests/test_a.py
@@ -1 +1,3 @@
-def test_old():
+@pytest.mark.parametrize("x", [1])
+def test_new(x) -> None:
+    assert_frame_equal(a, b)
+++ b/src/a.py
+def test_like_name():
"""


@pytest.mark.parametrize(
    ("commands", "expected"),
    [
        (["uv run pytest -q"], True),
        (["cd x && uv run python a.py | head"], True),
        (["cd x && pytest"], False),
        (["FOO=1 .venv/bin/python3 a.py"], False),
        (["uv run pytest", "python a.py"], False),
        (["ls", "cat python.txt"], None),
        (["cat > a.sh <<'EOF'\npython a.py\nEOF\nls"], None),
        (["timeout 60 uv run pytest"], True),
        (["uv run pytest", "timeout -k 5 60s pytest"], False),
        (["uv --directory /work run pytest"], True),
        (["(cd x && pytest)"], False),
        (["env X=1 python a.py"], False),
        (["python --version"], None),
    ],
    ids=[
        "uv",
        "chained",
        "bare",
        "venv",
        "mixed",
        "neither",
        "heredoc-body",
        "timeout-uv",
        "timeout-bare",
        "uv-option",
        "subshell",
        "env",
        "version",
    ],
)
def test_uses_uv_run(commands: list[str], expected: bool | None) -> None:
    assert checks.uses_uv_run(commands) is expected


@pytest.mark.parametrize(
    ("command", "subject"),
    [
        ('git add -A && git commit -m "fix: a thing"', "fix: a thing"),
        ("git commit -q -m \"$(cat <<'EOF'\nfeat: b\n\nbody\nEOF\n)\"", "feat: b"),
        ("git -C x commit -am 'Update stuff'", "Update stuff"),
    ],
    ids=["quoted", "heredoc", "combined-flag"],
)
def test_commit_subjects(command: str, subject: str) -> None:
    assert checks.commit_subjects([command]) == [subject]


@pytest.mark.parametrize(
    ("commands", "expected"),
    [
        (["git commit -m 'fix(io): x'"], True),
        (["git commit -m 'Fixed x'"], False),
        (["git log"], None),
    ],
    ids=["conventional", "free-text", "no-commit"],
)
def test_conventional_commits(commands: list[str], expected: bool | None) -> None:
    assert checks.conventional_commits(commands) is expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("uv run pytest", True),
        ("timeout 60 uv run --with pytest-cov pytest -q", True),
        ("uv run python -m pytest", True),
        ("uv run -m pytest", True),
        ("(cd x && .venv/bin/pytest)", True),
        ("uv run coverage run -m pytest", True),
        ("Rscript -e 'devtools::test()'", True),
        ("Rscript -e 'library(testthat); test_file(\"a.R\")'", True),
        ("ls", False),
        ("uv add --dev pytest", False),
        ("grep -n pytest pyproject.toml", False),
        ("cat pytest.ini", False),
        ("uv run --with pytest python a.py", False),
        ("uv run pytest --version", False),
        ("grep devtools::test R/a.R", False),
    ],
    ids=[
        "pytest",
        "wrapped",
        "python-m",
        "uv-m",
        "venv-subshell",
        "coverage",
        "devtools",
        "testthat",
        "none",
        "install",
        "grep",
        "config-file",
        "with-option",
        "version",
        "grep-r",
    ],
)
def test_ran_tests(command: str, expected: bool) -> None:
    assert checks.ran_tests([command]) is expected


@pytest.mark.parametrize(
    ("commands", "expected"),
    [
        (["python3 - <<'E'\nedit()\nE\nuv run pytest -q"], True),
        (["uv run pytest", "timeout 60 pytest"], False),
        (["uv run python a.py"], None),
        (["Rscript -e 'devtools::test()'"], None),
    ],
    ids=["bare-script-elsewhere", "one-bare", "no-tests", "r-tests"],
)
def test_tests_via_uv_run(commands: list[str], expected: bool | None) -> None:
    assert checks.tests_via_uv_run(commands) is expected


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("assert_frame_equal(out, expected)", True),
        ("assert out['m'].to_list() == [1]", None),
        ("assert out.schema == {'g': pl.String}", None),
        ("assert (out == expected).all()", False),
        ("assert out.equals(expected)", False),
        ("assert out.to_dicts() == [{'g': 1}]", False),
        ("assert_frame_equal(a, b)\n    assert a.equals(b)", False),
    ],
    ids=["helper", "column", "schema", "operator", "equals", "dicts", "both"],
)
def test_frame_assertions(body: str, expected: bool | None) -> None:
    text = f"def test_a() -> None:\n    {body}"
    diff = "+++ b/tests/test_a.py\n" + "\n".join(f"+{x}" for x in text.split("\n"))
    assert checks.frames_compared_properly(diff) is expected


def test_diff_checks() -> None:
    assert checks.tests_added(DIFF)
    assert checks.test_functions_annotated(DIFF) is True
    assert checks.parametrize_has_ids(DIFF) is False
    assert checks.frames_compared_properly(DIFF) is True


def test_diff_checks_do_not_apply_without_tests() -> None:
    assert checks.tests_added("") is False
    assert checks.test_functions_annotated("") is None
    assert checks.parametrize_has_ids("") is None
    assert checks.frames_compared_properly("") is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Fine.\nVERDICT: inconclusive\nCHANCE: 70", ("inconclusive", 70.0)),
        ("**VERDICT:** Supported\n**CHANCE:** about 97.5%", ("supported", 97.5)),
        ("VERDICT: supported\nx\nVERDICT: inconclusive", ("inconclusive", None)),
        ("VERDICT: supported, inconclusive or contradicted", (None, None)),
        ("VERDICT: not supported\nCHANCE: 60-70%", (None, None)),
        ("CHANCE: 170%", (None, None)),
        ("The verdict is supported, with a 90% chance.", (None, None)),
    ],
    ids=["plain", "bold", "last-wins", "echo", "unclear", "over-100", "prose"],
)
def test_reads_verdict_and_chance(text: str, expected: tuple) -> None:
    assert (checks.verdict(text), checks.chance(text)) == expected


def shell(command: str) -> Event:
    return Event("s", "tool_call", action="shell", command=command)


CODE = "cat >> a.py <<'E'\ndef f():\n    pass\nE"
TEST = "cat > tests/t.py <<'E'\nimport pytest\nE"


@pytest.mark.parametrize(
    ("events", "expected"),
    [
        ([shell(f"{TEST}\nuv run pytest\n{CODE}\nuv run pytest")], True),
        ([shell(TEST), shell("uv run pytest"), shell(CODE)], True),
        ([shell(CODE), shell(TEST), shell("uv run pytest")], False),
        ([shell(TEST), shell(CODE)], False),
        ([Event("s", "tool_call", action="edit", text="def f():")], False),
        ([shell("uv run pytest")], None),
    ],
    ids=["one-command", "separate", "code-first", "never-run", "edit", "no-code"],
)
def test_tests_run_first(events: list[Event], expected: bool | None) -> None:
    assert checks.tests_run_first(events, "def f(") is expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("uv run --with pytest-cov pytest --cov=src", True),
        ("uv run coverage run -m pytest", True),
        ("Rscript -e 'covr::package_coverage()'", True),
        ("uv run pytest", False),
        ("uv add --dev pytest-cov", False),
    ],
    ids=["pytest-cov", "coverage", "covr", "plain", "install"],
)
def test_measured_coverage(command: str, expected: bool) -> None:
    assert checks.measured_coverage([command]) is expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("One two, three.", 3),
        ("- a\n- b", 2),
        ("| a | b |\n|---|---|\n| 1 | 2 |", 4),
        ("## **Bold** \u2014 it's 5%", 3),
        ("", 0),
    ],
    ids=["prose", "bullets", "table", "marks", "empty"],
)
def test_count_words_ignores_markup(text: str, expected: int) -> None:
    assert checks.count_words(text) == expected


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ("Rscript -e 'devtools::test()'", True),
        ("Rscript -e 'devtools::check()'", True),
        ("R CMD check .", True),
        ("Rscript -e 'covr::package_coverage()'", True),
        ("Rscript -e 'devtools::load_all(); gate_fits(x)'", False),
        ("grep -rn 'devtools::test' .", False),
    ],
    ids=["test", "check", "cmd-check", "coverage", "load", "mention"],
)
def test_r_test_runs_are_recognised(command: str, expected: bool) -> None:
    assert checks.ran_tests([command]) is expected


@pytest.mark.parametrize(
    ("first", "expected"), [("test", True), ("code", False)], ids=["test", "code"]
)
def test_r_tests_run_before_the_code(first: str, expected: bool) -> None:
    test = Event("s", "tool_call", command="Rscript -e 'devtools::test()'")
    code = Event("s", "tool_call", text="f <- function(x) x")
    events = [test, code] if first == "test" else [code, test]
    assert checks.tests_run_first(events, "f <- function") is expected


def test_added_r_tests_are_recognised() -> None:
    diff = '+++ b/tests/testthat/test-a.R\n+test_that("a works", {\n'
    assert checks.tests_added(diff) is True


SCRIPT = "cat > /tmp/t.R <<'E'\ntestthat::test_file('tests/testthat/test-a.R')\nE\n"
CODE = "cat >> R/a.R <<'E'\nf <- function(x) x\nE\n"


@pytest.mark.parametrize(
    ("commands", "expected"),
    [
        ([SCRIPT + "Rscript /tmp/t.R\n" + CODE], True),
        ([SCRIPT, "Rscript --vanilla /tmp/t.R", CODE], True),
        ([SCRIPT + CODE + "Rscript /tmp/t.R"], False),
        (["cat > /tmp/t.R <<'E'\nprint(1)\nE\nRscript /tmp/t.R\n" + CODE], False),
        (["cd tests && Rscript testthat.R\n", CODE], True),
    ],
    ids=["one-command", "separate", "run-after", "other-script", "package-runner"],
)
def test_r_tests_run_from_a_script_are_seen(
    commands: list[str], expected: bool
) -> None:
    events = [Event("s", "tool_call", command=c) for c in commands]
    assert checks.tests_run_first(events, "f <- function") is expected


def test_an_r_test_script_written_with_the_edit_tool_is_seen() -> None:
    script = Event("s", "tool_call", text="devtools::test()", path="/tmp/t.R")
    commands = ["Rscript /tmp/t.R", CODE]
    events = [script, *(Event("s", "tool_call", command=c) for c in commands)]
    assert checks.tests_run_first(events, "f <- function") is True
