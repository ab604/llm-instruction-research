import pytest

from agentprobe import checks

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
    ],
    ids=["uv", "chained", "bare", "venv", "mixed", "neither", "heredoc-body"],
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
    [("uv run pytest", True), ("Rscript -e 'devtools::test()'", True), ("ls", False)],
    ids=["pytest", "testthat", "none"],
)
def test_ran_tests(command: str, expected: bool) -> None:
    assert checks.ran_tests([command]) is expected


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
