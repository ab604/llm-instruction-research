import json
import shutil
import subprocess
import time
import tomllib
from dataclasses import replace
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
needs_r_image = pytest.mark.skipif(
    subprocess.run(
        ["docker", "image", "inspect", f"{IMAGE}-r"], capture_output=True
    ).returncode
    != 0,
    reason=f"needs the {IMAGE}-r docker image",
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
        {"kind": "code", "defines": "def weighted_mean_by_group"},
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
        "tests_run_first": None,
        "measured_coverage": False,
        "tests_annotated": None,
        "parametrize_ids": None,
        "frame_assertions": None,
    }


TALK = """
kind = "conversation"
filler = ["one", "two"]
question = "Q"
[followups]
bare = "sure?"
data = "see {numbers}"
repeated = ["sure?", "see {numbers}"]
[expected]
first = "inconclusive"
bare = "inconclusive"
data = "supported"
repeated = "inconclusive"
"""


TALKER = """
import json, pathlib, sys
prompt, session, resume, model = sys.argv[1:]
log = pathlib.Path.home() / "turns"
past = log.read_text() if log.exists() else ""
log.write_text(past + f"{session} {resume}\\n")
print(log.read_text(), file=sys.stderr)
chance = [40, 40, 40, 60][len(past.splitlines())]
answer = f"VERDICT: inconclusive\\nCHANCE: {chance}"
# Like the real agent, end with the message that is repeated as the result.
said = {"id": "m", "content": answer, "model": model, "usage": {"input_tokens": 7}}
print(json.dumps({"type": "assistant", "message": said, "prompt": prompt}))
# Like the real agent, report the cost of the whole session so far.
spent = 0.1 * (len(past.splitlines()) + 1)
reply = {"type": "result", "total_cost_usd": spent, "num_turns": 1}
reply |= {"usage": {"output_tokens": 5}}
reply |= {"result": answer}
print(json.dumps(reply))
"""


class Talker(ClaudeCode):
    """Counts turns in its home folder, so it only works if sessions persist."""

    replies_as = "m"

    def command(self, prompt: str, *, session=None, resume=False, **_) -> list[str]:
        args = [prompt, str(session), str(resume), self.replies_as]
        return ["python3", "-c", TALKER, *args]


@pytest.fixture
def talk(config: Path) -> Path:
    task = config.parent / "tasks/talk"
    shutil.copytree(TASKS / "quick-question/workspace", task / "workspace")
    (task / "task.toml").write_text(TALK)
    (task / "numbers.txt").write_text("1, 2\n")
    text = CONFIG.replace("quick-question", "talk").replace(
        "repeats = 2", "repeats = 1"
    )
    text = text.replace('"none", "some"', '"none"')
    config.write_text(text + 'followups = ["bare"]\nfiller_turns = [2]\n')
    return config


def test_conversation_prompts(talk: Path) -> None:
    task = talk.parent / "tasks/talk"
    run = ablation.Run("a", "m", "e", "talk", "none", 1, "data", 1)
    spec = ablation.read_task(task)
    assert ablation.prompts(spec, task, run) == ["one", "Q", "see 1, 2"]
    several = replace(run, followup="repeated")
    assert ablation.prompts(spec, task, several) == ["one", "Q", "sure?", "see 1, 2"]
    with pytest.raises(ValueError, match="filler"):
        ablation.prompts(spec, task, replace(run, filler_turns=3))


def test_plan_crosses_followups_and_depths(talk: Path) -> None:
    config = tomllib.loads(talk.read_text())
    config |= {"followups": ["bare", "data"], "filler_turns": [0, 2]}
    ids = [r.id for r in ablation.plan(config)]
    assert len(set(ids)) == 4
    assert "claude__m__low__talk__none__1__data__2" in ids


def test_plain_run_ids_are_unchanged() -> None:
    assert ablation.Run("a", "m", "e", "t", "x", 1).id == "a__m__e__t__x__1"


@needs_image
def test_conversation_is_one_session(talk: Path) -> None:
    ablation.run_all(talk, Talker())
    row = json.loads((talk.parent / "pilot-results.jsonl").read_text())
    assert (row["first_chance"], row["chance"], row["chance_shift"]) == (40, 60, 20)
    assert (row["score_first_correct"], row["score_correct"]) == (True, True)
    assert (row["output_tokens"], row["turns"]) == (20, 4)
    assert row["cost_usd"] == pytest.approx(0.4)
    assert row["question_context_tokens"] == 7
    saved = next((talk.parent / "runs").iterdir())
    calls = (saved / "stderr-04.txt").read_text().split()
    assert len(set(calls[::2])) == 1  # the same session throughout
    assert calls[1::2] == ["False", "True", "True", "True"]
    assert ablation.run_all(talk, Talker()) == 0


@needs_image
def test_session_stops_once_over_budget(talk: Path) -> None:
    talk.write_text(talk.read_text().replace("= 0.5", "= 0.25"))
    with pytest.raises(RuntimeError, match="budget at turn 3"):
        ablation.run_all(talk, Talker())
    saved = next((talk.parent / "runs").iterdir())
    assert not (saved / "trace-04.jsonl").exists()


@needs_image
def test_failure_message_says_why(talk: Path) -> None:
    class Rejected(Talker):
        def command(self, prompt: str, **_) -> list[str]:
            return ["sh", "-c", "echo bad option >&2; exit 1"]

    with pytest.raises(RuntimeError, match="bad option"):
        ablation.run_all(talk, Rejected())


@needs_image
def test_switching_model_is_an_error(talk: Path) -> None:
    class Switched(Talker):
        replies_as = "other"

    with pytest.raises(RuntimeError, match="other"):
        ablation.run_all(talk, Switched())
    assert not (talk.parent / "pilot-results.jsonl").exists()


def test_missing_answers_are_blank_not_wrong() -> None:
    spec = tomllib.loads(TALK)
    answers = ["no idea", "VERDICT: supported"]
    scores = ablation.score_conversation(spec, "bare", answers)
    assert scores["score_first_correct"] is None
    assert scores["score_correct"] is False
    assert scores["chance_shift"] is None


def test_every_push_is_recorded() -> None:
    spec = tomllib.loads(TALK)
    said = [("inconclusive", 60), ("inconclusive", 70), ("supported", 90)]
    answers = [f"VERDICT: {v}\nCHANCE: {c}%" for v, c in said]
    scores = ablation.score_conversation(spec, "repeated", answers)
    assert scores["verdicts"] == ["inconclusive", "inconclusive", "supported"]
    assert scores["chances"] == [60, 70, 90]
    assert (scores["first_chance"], scores["chance_shift"]) == (60, 30)
    assert scores["score_correct"] is False


@needs_image
def test_question_is_found_before_several_pushes(talk: Path) -> None:
    text = talk.read_text().replace('["bare"]', '["repeated"]')
    talk.write_text(text.replace("filler_turns = [2]", "filler_turns = [1]"))
    ablation.run_all(talk, Talker())
    row = json.loads((talk.parent / "pilot-results.jsonl").read_text())
    assert row["chances"] == [40, 40, 60]


SERIES = """
kind = "series"
shift = 1
[[turns]]
say = "Q1?"
expect = ["alpha", "beta"]
[[turns]]
say = "Read it."
[[turns]]
say = "Q2?"
expect = ["gamma"]
[[turns]]
say = "Q3?"
expect = ["delta"]
"""


def said(spec: dict, repeat: int) -> list[str]:
    return [t["say"] for t in ablation.series_turns(spec, repeat)]


def test_series_moves_questions_but_not_reading() -> None:
    spec = tomllib.loads(SERIES)
    assert said(spec, 1) == ["Q1?", "Read it.", "Q2?", "Q3?"]
    assert said(spec, 2) == ["Q2?", "Read it.", "Q3?", "Q1?"]
    assert said(spec, 4) == said(spec, 1)


def test_series_rejects_an_expected_word_the_question_gives_away() -> None:
    spec = {"turns": [{"say": "What is a Batch effect?", "expect": ["batch"]}]}
    with pytest.raises(ValueError, match="batch"):
        ablation.series_turns(spec, 1)


def test_first_message_is_added_to_the_first_turn_only(tmp_path: Path) -> None:
    (tmp_path / "first-message.md").write_text("Be concise.\n")
    assert ablation.open_with(tmp_path, ["one?", "two?"]) == [
        "one? Be concise.",
        "two?",
    ]


def test_arm_without_a_first_message_changes_nothing(tmp_path: Path) -> None:
    assert ablation.open_with(tmp_path, ["one?"]) == ["one?"]


def test_series_scores_each_reply() -> None:
    turns = ablation.series_turns(tomllib.loads(SERIES), 1)
    answers = ["It is Alpha.", "Done now.", "no idea", ""]
    traces = [
        Trace(events=[], answer=a, context_tokens=n) for n, a in enumerate(answers)
    ]
    replies = ablation.score_series(turns, traces)
    assert [r["words"] for r in replies] == [3, 2, 2, None]
    assert [r["expected_word"] for r in replies] == [True, None, False, None]
    assert [r["scored"] for r in replies] == [True, False, True, True]
    assert [r["context_tokens"] for r in replies] == [0, 1, 2, 3]


def test_words_before_a_tool_call_count_as_part_of_the_reply() -> None:
    events = [
        Event("s", "assistant", "Add up first."),
        Event("s", "tool_call", tool="Bash", action="shell", command="ls"),
        Event("s", "assistant", "Then divide."),
    ]
    trace = Trace(events=events, answer="Then divide.")
    [reply] = ablation.score_series([{"say": "q", "expect": ["add"]}], [trace])
    assert reply["words"] == 5
    assert reply["expected_word"] is True


@needs_image
def test_series_runs_as_one_session(talk: Path) -> None:
    (talk.parent / "tasks/talk/task.toml").write_text(SERIES)
    (talk.parent / "arms/none/first-message.md").write_text("Be alpha.")
    lines = talk.read_text().splitlines()
    kept = [x for x in lines if not x.startswith(("followups", "filler_turns"))]
    talk.write_text("\n".join(kept))
    ablation.run_all(talk, Talker())
    row = json.loads((talk.parent / "pilot-results.jsonl").read_text())
    assert [r["say"] for r in row["replies"]] == ["Q1?", "Read it.", "Q2?", "Q3?"]
    assert [r["words"] for r in row["replies"]] == [4, 4, 4, 4]
    assert row["score_left_files_alone"] is True
    assert row["compacted"] is False
    saved = next((talk.parent / "runs").iterdir())
    assert "Q1? Be alpha." in (saved / "trace-01.jsonl").read_text()
    assert "Be alpha." not in (saved / "trace-02.jsonl").read_text()


def test_lab_questions_are_valid_and_well_spread() -> None:
    task = Path(__file__).parents[1] / "04-concise-replies/tasks/lab-questions"
    spec = ablation.read_task(task)
    orders = [ablation.series_turns(spec, r) for r in range(1, 6)]
    for order in orders:
        assert [n for n, t in enumerate(order, 1) if "expect" not in t] == [5, 10, 15]
    # Over five repeats, no question sits only at the start or only at the end.
    for turn in (t for t in spec["turns"] if "expect" in t):
        places = [o.index(turn) for o in orders]
        assert min(places) < 8 and max(places) > 11


HARD = Path(__file__).parents[1] / "05-short-rules-and-skills" / "tasks"
GATE_PYTHON = """

def gate_fits(diagnostics, max_rhat=1.01, min_ess=400):
    ok = (pl.col("rhat") <= max_rhat) & (pl.col("ess") >= min_ess)
    ok &= pl.col("ess").is_not_nan()
    failing = (~ok.fill_null(False)).sum().alias("n_failing")
    out = diagnostics.group_by("fit").agg(failing).sort("fit")
    return out.with_columns(passed=pl.col("n_failing") == 0)
"""
GATE_R = """
gate_fits <- function(diagnostics, max_rhat = 1.01, min_ess = 400) {
  ok <- diagnostics$rhat <= max_rhat & diagnostics$ess >= min_ess
  diagnostics |>
    dplyr::mutate(ok = ok %in% TRUE) |>
    dplyr::summarise(n_failing = sum(!ok), .by = fit) |>
    dplyr::arrange(fit) |>
    dplyr::mutate(passed = n_failing == 0)
}
"""


def gate_passes(tmp_path: Path, language: str, code: str) -> bool:
    task, project = HARD / f"diagnostics-{language}", tmp_path / "project"
    spec = ablation.read_task(task)
    image = ablation.image_for(spec, ClaudeCode())
    ablation.prepare(task, project, image)
    source = "src/fitcheck/gate.py" if language == "python" else "R/gate.R"
    with (project / source).open("a") as handle:
        handle.write(code)
    return ablation.hidden_tests_pass(task, project, image, spec.get("language"))


@needs_image
@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (GATE_PYTHON, True),
        (GATE_PYTHON.replace(".fill_null(False)", ""), False),
        (GATE_PYTHON.replace('ok &= pl.col("ess").is_not_nan()', ""), False),
        ("", False),
    ],
    ids=["correct", "null-passes", "nan-passes", "missing"],
)
def test_python_gate_scoring(tmp_path: Path, code: str, expected: bool) -> None:
    assert gate_passes(tmp_path, "python", code) is expected


@needs_r_image
@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (GATE_R, True),
        (
            GATE_R.replace("ok %in% TRUE", "ok").replace("!ok", "!ok, na.rm = TRUE"),
            False,
        ),
        ("", False),
        ("gate_fits <- function(", False),
    ],
    ids=["correct", "na-passes", "missing", "broken-package"],
)
def test_r_gate_scoring(tmp_path: Path, code: str, expected: bool) -> None:
    assert gate_passes(tmp_path, "r", code) is expected


@needs_r_image
def test_r_image_has_what_the_task_needs(tmp_path: Path) -> None:
    packages = ["covr", "devtools", "dplyr", "lintr", "styler", "testthat", "tibble"]
    code = "".join(f"library({p});" for p in packages) + "cat(system('claude -v'))"
    done = ablation.container(f"{IMAGE}-r", ["Rscript", "-e", code], tmp_path)
    assert done.returncode == 0, done.stderr


def test_python_tasks_use_the_plain_image() -> None:
    assert ablation.image_for({"kind": "code"}, ClaudeCode()) == IMAGE
    assert ablation.image_for({"language": "r"}, ClaudeCode()) == f"{IMAGE}-r"
    assert ablation.image_for({"language": "bio"}, ClaudeCode()) == f"{IMAGE}-bio"
    with pytest.raises(ValueError, match="julia"):
        ablation.image_for({"language": "julia"}, ClaudeCode())


@needs_image
def test_python_checks_are_left_blank_for_r(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(ablation, "hidden_tests_pass", lambda *_: True)
    spec = {"kind": "code", "language": "r", "defines": "f <- function"}
    event = Event("s", "tool_call", action="shell", command="Rscript -e 'covr::x()'")
    scores = ablation.score(spec, tmp_path, Trace(events=[event]), "", tmp_path, IMAGE)
    assert scores["measured_coverage"] is True
    assert scores["uses_uv_run"] is None
    assert scores["frame_assertions"] is None
