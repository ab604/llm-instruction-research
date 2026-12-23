import json
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from agentprobe import ablation
from agentprobe.adapters import ClaudeCode
from agentprobe.cli import main
from agentprobe.events import Event, Trace

TASKS = Path(__file__).parents[1] / "02-instruction-ablation" / "tasks"
IMAGE = ClaudeCode.image
needs_image = pytest.mark.skipif(
    subprocess.run(
        ["docker", "image", "inspect", IMAGE], capture_output=True
    ).returncode
    != 0,
    reason=f"needs the {IMAGE} docker image",
)
CONFIG = """
agent = "claude"
model = "m"
effort = "low"
tasks = ["quick-question"]
arms = ["none", "some"]
repeats = 2
seed = 1
max_usd_per_run = 0.5
timeout_seconds = 30
"""
GOOD = """

def weighted_mean_by_group(frame, value, weight, group):
    ok = pl.col(value).is_not_null() & pl.col(weight).is_not_null()
    total = pl.col(weight).filter(ok).sum()
    top = (pl.col(value) * pl.col(weight)).filter(ok).sum()
    mean = pl.when(total != 0).then(top / total).cast(pl.Float64)
    return frame.group_by(group).agg(mean.alias("weighted_mean")).sort(group)
"""


class FakeAgent(ClaudeCode):
    """Edits a file and answers, without calling any model."""

    def command(self, prompt: str, **_: object) -> list[str]:
        row = {"type": "result", "result": "`site_a_12`", "total_cost_usd": 0.0}
        return [
            "sh",
            "-c",
            f"ls ~/.claude; echo x >> names.py; echo '{json.dumps(row)}'",
        ]

    def parse(self, lines, session=""):
        return super().parse([x for x in lines if x.startswith("{")], session)


@pytest.fixture
def config(tmp_path: Path) -> Path:
    shutil.copytree(TASKS / "quick-question", tmp_path / "tasks/quick-question")
    (tmp_path / "arms/none").mkdir(parents=True)
    (tmp_path / "arms/some/rules").mkdir(parents=True)
    (tmp_path / "arms/some/rules/a.md").write_text("three short words")
    path = tmp_path / "pilot.toml"
    path.write_text(CONFIG)
    return path


def test_plan_is_balanced_and_reproducible() -> None:
    config = {"agent": "a", "model": "m", "effort": "e", "seed": 1, "repeats": 3}
    config |= {"tasks": ["t1", "t2"], "arms": ["x", "y"]}
    runs = ablation.plan(config)
    assert runs == ablation.plan(config)
    assert len(set(runs)) == 12
    assert {r.repeat for r in runs[:4]} == {1}


@needs_image
def test_batch_scores_and_resumes(config: Path) -> None:
    agent = FakeAgent()
    assert ablation.run_all(config, agent, limit=1) == 1
    assert ablation.run_all(config, agent) == 3
    assert ablation.run_all(config, agent) == 0
    text = (config.parent / "pilot-results.jsonl").read_text()
    rows = [json.loads(x) for x in text.splitlines()]
    assert all(r["score_correct"] for r in rows)
    assert not any(r["score_left_files_alone"] for r in rows)
    assert {r["arm"]: r["arm_words"] for r in rows} == {"none": 0, "some": 3}


@needs_image
def test_api_failure_is_an_error_not_a_score(config: Path) -> None:
    class LoggedOut(FakeAgent):
        def command(self, prompt: str, **_: object) -> list[str]:
            row = {"type": "result", "total_cost_usd": 0}
            row["terminal_reason"] = "api_error"
            return ["echo", json.dumps(row)]

    with pytest.raises(RuntimeError, match="did not finish"):
        ablation.run_all(config, LoggedOut())


@needs_image
def test_unfinished_run_is_an_error_not_a_score(config: Path) -> None:
    class Broken(FakeAgent):
        def command(self, prompt: str, **_: object) -> list[str]:
            return ["true"]

    with pytest.raises(RuntimeError, match="did not finish"):
        ablation.run_all(config, Broken())
    assert not (config.parent / "pilot-results.jsonl").exists()


def test_run_without_go_only_lists(config: Path, capsys) -> None:
    main(["run", str(config)])
    assert "4 runs, at most $2.00" in capsys.readouterr().out
    assert not (config.parent / "runs").exists()


def test_snapshot(tmp_path: Path, capsys) -> None:
    (tmp_path / "rules").mkdir()
    (tmp_path / "rules/a.md").write_text("one two")
    main(["snapshot", str(tmp_path / "rules"), str(tmp_path / "arm")])
    assert "2 words" in capsys.readouterr().out


def test_go_needs_credentials(config: Path, monkeypatch) -> None:
    for key in ClaudeCode.credentials:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(SystemExit):
        main(["run", str(config), "--go"])


@needs_image
def test_container_hides_the_host(tmp_path: Path) -> None:
    done = ablation.container(IMAGE, ["ls", str(Path.home()), "/media"], tmp_path)
    assert done.stdout.replace("/media:", "").strip() == ""


@needs_image
def test_container_timeout_leaves_nothing_running(tmp_path: Path) -> None:
    with pytest.raises(subprocess.TimeoutExpired):
        ablation.container(IMAGE, ["sleep", "60"], tmp_path, timeout=2)
    args = ["docker", "ps", "-q", "--filter", f"volume={tmp_path}"]
    # Docker can take a moment to remove a container it has already killed.
    deadline = time.monotonic() + 5
    while left := subprocess.run(args, capture_output=True, text=True).stdout:
        assert time.monotonic() < deadline, f"still running: {left}"
        time.sleep(0.1)


def test_docker_failure_is_not_a_failed_test(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="container failed"):
        ablation.container("agentprobe-no-such-image:0", ["true"], tmp_path)


def test_fingerprint_changes_with_content(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("one")
    before = ablation.fingerprint(tmp_path)
    (tmp_path / "a.md").write_text("two")
    assert ablation.fingerprint(tmp_path) != before


@needs_image
@pytest.mark.parametrize(
    ("code", "expected"),
    [(GOOD, True), ("", False), (GOOD.replace(".filter(ok)", ""), False)],
    ids=["correct", "missing", "ignores-null-rule"],
)
def test_weighted_mean_scoring(tmp_path: Path, code: str, expected: bool) -> None:
    task = TASKS / "weighted-mean"
    ablation.prepare(task, tmp_path / "project", IMAGE)
    with (tmp_path / "project/src/labstats/summary.py").open("a") as handle:
        handle.write(code)
    assert ablation.hidden_tests_pass(task, tmp_path / "project", IMAGE) is expected
    assert (
        ablation.checks.added_lines(ablation.collect_diff(tmp_path / "project"))
        == code.splitlines()
    )


@needs_image
def test_code_task_scorecard(tmp_path: Path) -> None:
    task, project = TASKS / "weighted-mean", tmp_path / "project"
    ablation.prepare(task, project, IMAGE)
    with (project / "src/labstats/summary.py").open("a") as handle:
        handle.write(GOOD)
    event = Event("s", "tool_call", action="shell", command="uv run pytest")
    scores = ablation.score(
        {"kind": "code"},
        task,
        Trace(events=[event]),
        ablation.collect_diff(project),
        project,
        IMAGE,
    )
    assert scores == {
        "correct": True,
        "tests_added": False,
        "ran_tests": True,
        "uses_uv_run": True,
        "tests_via_uv_run": True,
        "tests_annotated": None,
        "parametrize_ids": None,
        "frame_assertions": None,
    }
