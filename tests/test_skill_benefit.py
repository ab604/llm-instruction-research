import importlib.util
import shutil
import subprocess
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

from agentprobe import ablation
from agentprobe.adapters import ClaudeCode

FOLDER = Path(__file__).parents[1] / "11-skill-benefit"
TARGETS = {
    "auc-direction": "R/evaluate.R",
    "bootstrap-groups": "R/summary.R",
    "paired-counts": "count.sh",
}


def load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        f"benefit_{name}", FOLDER / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("answer", ["right", "wrong"], ids=["right", "wrong"])
@pytest.mark.parametrize("name", TARGETS, ids=list(TARGETS))
def test_hidden_tests_tell_answers_apart(
    name: str, answer: str, tmp_path: Path
) -> None:
    task = FOLDER / "tasks" / name
    spec = ablation.read_task(task)
    image = ablation.image_for(spec, ClaudeCode())
    found = (
        shutil.which("docker")
        and not subprocess.run(
            ["docker", "image", "inspect", image], capture_output=True
        ).returncode
    )
    if not found:
        pytest.skip(f"needs the {image} docker image")
    workspace = tmp_path / "project"
    ablation.prepare(task, workspace, image)
    target = workspace / TARGETS[name]
    before = target.read_text() if target.exists() else ""
    (source,) = (FOLDER / "answers" / name).glob(f"{answer}.*")
    target.write_text(before + "\n" + source.read_text())
    passed = ablation.hidden_tests_pass(task, workspace, image, spec["language"])
    assert passed == (answer == "right")


def test_config_names_every_task() -> None:
    config = tomllib.loads((FOLDER / "baseline.toml").read_text())
    assert sorted(config["tasks"]) == sorted(TARGETS)


@pytest.mark.parametrize(
    ("name", "hints"),
    [
        ("auc-direction", ["direction", "levels", "backwards"]),
        ("bootstrap-groups", ["one value", "single", "sample"]),
        ("paired-counts", ["-p", "countReadPairs", "fragment", "reads"]),
    ],
    ids=list(TARGETS),
)
def test_prompt_does_not_give_the_trap_away(name: str, hints: list[str]) -> None:
    task = FOLDER / "tasks" / name
    shown = ablation.read_task(task)["prompt"].replace("paired-end", "")
    shown += (task / "workspace" / "README.md").read_text().replace("RNA-seq", "")
    assert not [h for h in hints if h in shown]


def test_report_counts_right_answers_and_model_switches() -> None:
    row = {"task": "t", "arm": "rules", "cost_usd": 0.2, "model": "m"}
    rows = [
        row | {"score_correct": True, "resolved_model": "m"},
        row | {"score_correct": False, "resolved_model": "other"},
    ]
    (summary,) = load("report").summarise(rows)
    assert (summary["right"], summary["runs"], summary["other_model"]) == (1, 2, 1)


def test_only_the_sentence_naming_the_skills_is_removed() -> None:
    rules = (
        "# T\n\nWorked examples are in the testing skills: open `a` for\nb.\n\n## R\n"
    )
    assert load("make_arms").unpoint(rules) == "# T\n\n## R\n"


def test_rules_without_that_sentence_are_an_error() -> None:
    with pytest.raises(ValueError, match="does not name the testing skills"):
        load("make_arms").unpoint("# T\n")
