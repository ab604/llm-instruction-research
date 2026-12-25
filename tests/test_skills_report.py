import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

PATH = Path(__file__).parents[1] / "05-short-rules-and-skills" / "report.py"


@pytest.fixture(scope="module")
def report() -> ModuleType:
    spec = importlib.util.spec_from_file_location("skills_report", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(arm: str, cost: float = 0.1, skills: tuple = (), **scores: bool | None) -> dict:
    row = {"task": "diagnostics-r", "arm": arm, "cost_usd": cost}
    row |= {"skills_opened": list(skills), "repeat": 1}
    return row | {f"score_{k}": v for k, v in scores.items()}


def test_rules_are_counted_by_task_and_arm(report: ModuleType) -> None:
    rows = [run("none", correct=True), run("none", correct=False)]
    table = report.followed(rows, "correct")
    assert table == {("diagnostics-r", "none"): (1, 2)}


def test_a_rule_that_never_came_up_is_not_a_failure(report: ModuleType) -> None:
    rows = [run("none", tests_annotated=None), run("trimmed", tests_annotated=True)]
    assert report.followed(rows, "tests_annotated") == {
        ("diagnostics-r", "none"): (0, 0),
        ("diagnostics-r", "trimmed"): (1, 1),
    }


@pytest.mark.parametrize(
    ("skills", "expected"),
    [(["tdd-workflow"], 1), (["python-testing"], 0), ([], 0)],
    ids=["right", "wrong-language", "none"],
)
def test_only_the_skill_for_the_language_counts(
    report: ModuleType, skills: list[str], expected: int
) -> None:
    rows = [run("trimmed-skill", skills=skills)]
    found = report.opened_right_skill(rows)
    assert found == {("diagnostics-r", "trimmed-skill"): (expected, 1)}


def test_cost_shows_the_spread(report: ModuleType) -> None:
    rows = [run("none", cost=c) for c in (0.3, 0.1, 0.2)]
    assert report.cost(rows) == {("diagnostics-r", "none"): (0.2, 0.1, 0.3)}
