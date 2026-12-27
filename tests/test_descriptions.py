import importlib.util
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

from agentprobe import ablation

FOLDER = Path(__file__).parents[1] / "10-skill-descriptions"


def load(name: str) -> ModuleType:
    path = FOLDER / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"descriptions_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def report() -> ModuleType:
    return load("report")


@pytest.fixture(scope="module")
def make_arms() -> ModuleType:
    return load("make_arms")


def run(*skills: str) -> dict:
    return {"task": "r-bug", "arm": "new", "skills_opened": list(skills)}


def test_only_the_expected_skill_counts(report: ModuleType) -> None:
    rows = [run("tdd-workflow", "r-style-guide"), run("r-style-guide"), run()]
    assert report.counted(rows) == {("r-bug", "new"): (1, 3)}


def test_every_task_has_an_expected_skill(report: ModuleType) -> None:
    configs = [tomllib.loads(p.read_text()) for p in FOLDER.glob("*.toml")]
    planned = [t for c in configs for t in c["tasks"]]
    assert sorted(planned) == sorted(report.EXPECTED)
    assert all((FOLDER / "tasks" / t / "task.toml").exists() for t in planned)


def test_prompts_do_not_name_the_skill(report: ModuleType) -> None:
    for task, skill in report.EXPECTED.items():
        assert skill not in ablation.read_task(FOLDER / "tasks" / task)["prompt"]


def test_only_the_description_changes(make_arms: ModuleType) -> None:
    skill = "---\nname: a\ndescription: Old.\n---\n\ndescription: keep\n"
    expected = skill.replace("description: Old.", 'description: "New: words."')
    assert make_arms.describe(skill, "New: words.") == expected


def test_a_missing_description_is_an_error(make_arms: ModuleType) -> None:
    with pytest.raises(ValueError, match="no description field"):
        make_arms.describe("# Body\n", "New.")


def test_the_rule_naming_the_skills_is_removed(make_arms: ModuleType) -> None:
    text = f"# Tests\n\n{make_arms.POINTED}\n"
    assert make_arms.unpoint(text) == f"# Tests\n\n{make_arms.POINTER}\n"


def test_rules_without_that_line_are_an_error(make_arms: ModuleType) -> None:
    with pytest.raises(ValueError, match="does not name the testing skills"):
        make_arms.unpoint("# Tests\n")
