import importlib.util
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

from agentprobe import ablation
from agentprobe.events import Event, Trace

FOLDER = Path(__file__).parents[1] / "09-skill-opening"


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def report() -> ModuleType:
    return load("report")


@pytest.fixture(scope="module")
def make_arms() -> ModuleType:
    return load("make_arms")


def run(task: str, *skills: str) -> dict:
    return {"task": task, "arm": "a", "skills_opened": list(skills), "cost_usd": 0.1}


def test_an_opening_task_needs_no_hidden_tests(tmp_path: Path) -> None:
    trace = Trace(events=[Event("s", "tool_call", skill="r-bayes")])
    spec = {"kind": "opening", "prompt": "p"}
    assert ablation.score(spec, tmp_path, trace, "", tmp_path, "no-image") == {}


@pytest.mark.parametrize(
    ("task", "skills", "expected"),
    [
        ("r-bayes", ["r-bayes"], True),
        ("r-bayes", ["r-style-guide", "r-bayes"], True),
        ("r-bayes", ["python-bayes"], False),
        ("r-bayes", [], False),
        ("no-skill-needed", [], True),
        ("no-skill-needed", ["r-bayes"], False),
        ("diagnostics-r", ["r-testing"], True),
    ],
    ids=[
        "right",
        "right-and-another",
        "wrong-language",
        "none-opened",
        "none-needed",
        "opened-without-need",
        "renamed",
    ],
)
def test_right_skill(
    report: ModuleType, task: str, skills: list[str], expected: bool
) -> None:
    assert report.right(run(task, *skills)) is expected


def test_openings_are_counted_by_task_and_arm(report: ModuleType) -> None:
    rows = [run("r-bayes", "r-bayes"), run("r-bayes")]
    assert report.counted(rows) == {("r-bayes", "a"): (1, 2)}


def test_every_task_has_an_expected_skill(report: ModuleType) -> None:
    planned = set()
    for path in FOLDER.glob("*.toml"):
        planned |= set(tomllib.loads(path.read_text())["tasks"])
    assert planned == set(report.EXPECTED)
    assert all((FOLDER / "tasks" / t / "task.toml").exists() for t in planned)


def test_prompts_do_not_name_the_skill(report: ModuleType) -> None:
    for task, skills in report.EXPECTED.items():
        prompt = ablation.read_task(FOLDER / "tasks" / task)["prompt"].lower()
        assert not [s for s in skills if s in prompt]


SKILL = "---\nname: old\ndescription: Old words.\n---\n\n# Body\n\ndescription: keep\n"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"name": "new"}, SKILL.replace("name: old", "name: new")),
        (
            {"description": "New."},
            SKILL.replace("description: Old words.", "description: New."),
        ),
    ],
    ids=["name", "description"],
)
def test_only_the_named_field_changes(
    make_arms: ModuleType, change: dict[str, str], expected: str
) -> None:
    assert make_arms.with_field(SKILL, **change) == expected


def test_a_missing_field_is_an_error(make_arms: ModuleType) -> None:
    with pytest.raises(ValueError, match="no name field"):
        make_arms.with_field("# Body\n", name="new")
