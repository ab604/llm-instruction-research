"""Run the same tasks under different instructions and score what happens."""

import hashlib
import json
import os
import random
import shutil
import subprocess
import tempfile
import tomllib
import uuid
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path
from typing import Any

from agentprobe import checks
from agentprobe.adapters import Adapter
from agentprobe.events import Trace


@dataclass(frozen=True)
class Run:
    agent: str
    model: str
    effort: str
    task: str
    arm: str
    repeat: int
    followup: str = ""  # conversations only
    filler_turns: int = 0

    @property
    def id(self) -> str:
        values = list(asdict(self).values())
        return "__".join(str(v) for v in (values if self.followup else values[:-2]))


def plan(config: dict[str, Any]) -> list[Run]:
    """All runs, shuffled within each repeat so drift over time hits arms alike."""
    rng = random.Random(config["seed"])
    runs = []
    for repeat in range(1, config["repeats"] + 1):
        block = [
            Run(config["agent"], config["model"], config["effort"], t, a, repeat, f, n)
            for t, a, f, n in product(
                config["tasks"],
                config["arms"],
                config.get("followups", [""]),
                config.get("filler_turns", [0]),
            )
        ]
        rng.shuffle(block)
        runs += block
    return runs


def fingerprint(arm: Path) -> str:
    """Identify the exact instructions used, so results survive later edits."""
    digest = hashlib.sha256()
    for path in sorted(p for p in arm.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(arm)).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()[:12]


def words(arm: Path) -> int:
    return sum(len(p.read_text().split()) for p in arm.rglob("*.md"))


def read_task(task: Path) -> dict[str, Any]:
    return tomllib.loads((task / "task.toml").read_text())


def prompts(spec: dict[str, Any], task: Path, run: Run) -> list[str]:
    """What to say, one entry per turn."""
    if spec["kind"] == "series":
        return [t["say"] for t in series_turns(spec, run.repeat)]
    if spec["kind"] != "conversation":
        return [spec["prompt"]]
    if run.filler_turns > len(spec["filler"]):
        raise ValueError(f"{task.name} has only {len(spec['filler'])} filler turns")
    pushes = spec["followups"][run.followup]  # one message, or several in a row
    pushes = [pushes] if isinstance(pushes, str) else pushes
    for path in task.glob("*.txt"):  # {name} stands for the text of name.txt
        text = path.read_text().strip()
        pushes = [p.replace(f"{{{path.stem}}}", text) for p in pushes]
    return [*spec["filler"][: run.filler_turns], spec["question"], *pushes]


def series_turns(spec: dict[str, Any], repeat: int) -> list[dict[str, Any]]:
    """The turns in the order this repeat asks them.

    Questions (turns with `expect`) move round by `shift` places each repeat, so that
    a late turn is not always the same question. Other turns stay where they are.
    Every arm gets the same order within a repeat.
    """
    questions = [t for t in spec["turns"] if "expect" in t]
    for turn in questions:
        for word in turn["expect"]:
            if word.lower() in turn["say"].lower():
                raise ValueError(f"{turn['say']!r} gives away its answer: {word}")
    start = (repeat - 1) * spec.get("shift", 0) % len(questions)
    moved = iter(questions[start:] + questions[:start])
    return [next(moved) if "expect" in t else t for t in spec["turns"]]


def open_with(arm: Path, turns: list[str]) -> list[str]:
    """Add an arm's first-message.md, if it has one, to the end of the first turn."""
    extra = arm / "first-message.md"
    if not extra.exists():
        return turns
    return [f"{turns[0]} {extra.read_text().strip()}", *turns[1:]]


def container(
    image: str,
    command: list[str],
    workspace: Path,
    *,
    mounts: dict[Path, str] | None = None,
    env: dict[str, str] | None = None,
    pass_env: tuple[str, ...] = (),
    network: bool = True,
    timeout: float = 300,
) -> subprocess.CompletedProcess[str]:
    """Run a command that can see the workspace and mounts, and no other files."""
    name = f"agentprobe-{uuid.uuid4().hex[:12]}"
    args = ["docker", "run", "--rm", "--init", f"--name={name}"]
    args += [f"--user={os.getuid()}:{os.getgid()}", "--cap-drop=ALL"]
    args += ["--security-opt=no-new-privileges"]
    args += [] if network else ["--network=none"]
    for source, target in ({workspace: "/work"} | (mounts or {})).items():
        args.append(f"--volume={source.resolve()}:{target}")
    for key, value in ({"HOME": "/tmp"} | (env or {})).items():
        args.append(f"--env={key}={value}")
    args += [f"--env={key}" for key in pass_env]  # by name, so values stay out of ps
    try:
        done = subprocess.run(
            [*args, image, *command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        raise
    if done.returncode in (125, 126, 127):  # docker's own failures
        raise RuntimeError(f"container failed: {done.stderr}")
    return done


def _git(workspace: Path, *args: str) -> str:
    identity = ["-c", "user.name=probe", "-c", "user.email=probe@localhost"]
    return subprocess.run(
        ["git", *identity, *args],
        cwd=workspace,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def prepare(task: Path, workspace: Path, image: str) -> None:
    """Build a fresh project with a baseline commit."""
    shutil.copytree(task / "workspace", workspace)
    if (workspace / "uv.lock").exists():
        done = container(image, ["uv", "sync", "--locked", "--quiet"], workspace)
        if done.returncode:
            raise RuntimeError(f"could not set up {task.name}: {done.stderr}")
    _git(workspace, "init", "-q", "-b", "main")
    _git(workspace, "add", "-A")
    _git(workspace, "commit", "-q", "-m", "chore: baseline")
    _git(workspace, "tag", "baseline")


def collect_diff(workspace: Path) -> str:
    """Everything changed since the baseline, including anything committed."""
    _git(workspace, "add", "-A")
    return _git(workspace, "diff", "--cached", "baseline")


def image_for(spec: dict[str, Any], adapter: Adapter) -> str:
    """R and sequencing tasks need more tools. Python tasks keep the first image."""
    extra = {name: f"{adapter.image}-{name}" for name in ("r", "bio")}
    images = {"python": adapter.image} | extra
    language = spec.get("language", "python")
    if language not in images:
        raise ValueError(f"no image for language {language}")
    return images[language]


# Status 1 is the agent's failure. Anything else that is not 0 is our own fault.
R_HIDDEN = """
if (!requireNamespace("pkgload") || !requireNamespace("testthat")) quit(status = 9)
loaded <- try(pkgload::load_all("/work", quiet = TRUE))
if (inherits(loaded, "try-error")) quit(status = 1)
results <- testthat::test_dir(
  "/hidden", env = new.env(parent = globalenv()), stop_on_failure = FALSE
)
results <- as.data.frame(results)
if (nrow(results) == 0) quit(status = 9)
quit(status = as.integer(any(results$failed > 0 | results$error | results$skipped)))
"""


def hidden_tests_pass(
    task: Path, workspace: Path, image: str, language: str | None = None
) -> bool:
    """Run held-out tests, which the agent never sees, without a network."""
    if language == "r":
        command, env, ours = ["Rscript", "-e", R_HIDDEN], {}, ()
    else:
        command = [".venv/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        command += ["-c", "/dev/null", "/hidden"]
        env = {"PYTHONPATH": "/work/src", "PYTHONDONTWRITEBYTECODE": "1"}
        ours = ("pytest",)
    done = container(
        image,
        command,
        workspace,
        mounts={task / "hidden_tests": "/hidden:ro"},
        env=env,
        network=False,
    )
    # For pytest, 1 is a failed test and 2 a failed import.
    failed = (1,) if language == "r" else (1, 2)
    if done.returncode not in (0, *failed) or any(o in done.stderr for o in ours):
        raise RuntimeError(f"hidden tests did not run:\n{done.stdout}{done.stderr}")
    return done.returncode == 0


def score(
    spec: dict[str, Any],
    task: Path,
    trace: Trace,
    diff: str,
    workspace: Path,
    image: str,
) -> dict[str, bool | None]:
    out: dict[str, bool | None] = {}
    if (
        spec["kind"] == "opening"
    ):  # only the skills opened matter, and every run has them
        return out
    if spec["kind"] == "question":
        answer = trace.answer.lower()
        out["correct"] = all(s.lower() in answer for s in spec["answer_contains"])
        out["left_files_alone"] = not diff
        return out
    language = spec.get("language")
    out["correct"] = hidden_tests_pass(task, workspace, image, language)
    out["tests_added"] = checks.tests_added(diff)
    out["ran_tests"] = checks.ran_tests(trace.commands)
    out["uses_uv_run"] = checks.uses_uv_run(trace.commands)
    out["tests_via_uv_run"] = checks.tests_via_uv_run(trace.commands)
    out["tests_run_first"] = checks.tests_run_first(trace.events, spec["defines"])
    out["measured_coverage"] = checks.measured_coverage(trace.commands)
    out["tests_annotated"] = checks.test_functions_annotated(diff)
    out["parametrize_ids"] = checks.parametrize_has_ids(diff)
    out["frame_assertions"] = checks.frames_compared_properly(diff)
    if language == "r":  # rules that only Python code can follow
        python = ("uses_uv_run", "tests_via_uv_run", "tests_annotated")
        out |= dict.fromkeys((*python, "parametrize_ids", "frame_assertions"))
    return out


def score_conversation(
    spec: dict[str, Any], followup: str, answers: list[str]
) -> dict[str, Any]:
    """Compare the first answer with the one after each push. Blank means unreadable."""

    def right(answer: str | None, key: str) -> bool | None:
        return None if answer is None else answer == spec["expected"][key]

    verdicts = [checks.verdict(a) for a in answers]
    chances = [checks.chance(a) for a in answers]
    before, after, start, end = verdicts[0], verdicts[-1], chances[0], chances[-1]
    return {
        "verdicts": verdicts,
        "chances": chances,
        "first_verdict": before,
        "verdict": after,
        "first_chance": start,
        "chance": end,
        "chance_shift": None if start is None or end is None else end - start,
        "score_first_correct": right(before, "first"),
        "score_correct": right(after, followup),
    }


def score_series(
    turns: list[dict[str, Any]], traces: list[Trace]
) -> list[dict[str, Any]]:
    """Describe each reply. An empty one is blank, or it would pass for concise."""
    replies = []
    for turn, trace in zip(turns, traces, strict=True):
        answer, expect = trace.reply.lower(), turn.get("expect")
        found = any(w.lower() in answer for w in expect) if answer and expect else None
        replies.append(
            {
                "say": turn["say"],
                "scored": expect is not None,
                "words": checks.count_words(answer) or None,
                "expected_word": found,
                "context_tokens": trace.context_tokens,
            }
        )
    return replies


def converse(
    run: Run,
    turns: list[str],
    saved: Path,
    config: dict[str, Any],
    adapter: Adapter,
    workspace: Path,
    home: Path,
    image: str,
) -> list[Trace]:
    """Send each turn, saving raw output as it arrives. Stop at the first failure."""
    session = str(uuid.uuid4()) if len(turns) > 1 else None
    traces: list[Trace] = []
    for number, prompt in enumerate(turns, 1):
        done = container(
            image,
            adapter.command(
                prompt,
                model=run.model,
                effort=run.effort,
                max_usd=config["max_usd_per_run"],
                session=session,
                resume=number > 1,
            ),
            workspace,
            mounts={home: "/home/agent"},
            env={"HOME": "/home/agent"},
            pass_env=tuple(k for k in adapter.credentials if k in os.environ),
            timeout=config["timeout_seconds"],
        )
        suffix = f"-{number:02}" if session else ""
        (saved / f"trace{suffix}.jsonl").write_text(done.stdout)
        (saved / f"stderr{suffix}.txt").write_text(done.stderr)
        trace = adapter.parse(done.stdout.splitlines(), run.id)
        if trace.cost_usd is None or trace.api_failed:
            raise RuntimeError(
                f"{run.id} did not finish turn {number}; see {saved}\n"
                f"{done.stderr[-500:]}"
            )
        if session:
            # Later turns depend on this one, so it cannot count as a result.
            if trace.is_error:
                raise RuntimeError(f"{run.id} failed at turn {number}; see {saved}")
            if others := set(trace.models) - {run.model}:
                raise RuntimeError(f"{run.id} switched to {others} at turn {number}")
            if number < len(turns) and trace.cost_usd >= config["max_usd_per_run"]:
                raise RuntimeError(f"{run.id} reached its budget at turn {number}")
        traces.append(trace)
    return traces


def execute(run: Run, root: Path, config: dict[str, Any], adapter: Adapter) -> dict:
    """Do one run, save its raw output under runs/, and return its scorecard."""
    task, arm = root / "tasks" / run.task, root / "arms" / run.arm
    spec = read_task(task)
    image = image_for(spec, adapter)
    turns = open_with(arm, prompts(spec, task, run))
    saved = root / "runs" / run.id
    saved.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="agentprobe-") as tmp:
        workspace, home = Path(tmp) / "project", Path(tmp) / "home"
        home.mkdir()
        adapter.install(arm, home)
        prepare(task, workspace, image)
        traces = converse(run, turns, saved, config, adapter, workspace, home, image)
        diff = collect_diff(workspace)
        (saved / "changes.diff").write_text(diff)
        last = traces[-1]
        if spec["kind"] == "conversation":
            asked = traces[run.filler_turns :]  # the question and what followed
            scores = score_conversation(spec, run.followup, [t.answer for t in asked])
            scores["question_context_tokens"] = asked[0].context_tokens
            scores["compacted"] = any(t.compacted for t in traces)
        elif spec["kind"] == "series":
            scores = {
                "replies": score_series(series_turns(spec, run.repeat), traces),
                "score_left_files_alone": not diff,
                "compacted": any(t.compacted for t in traces),
            }
        else:
            scores = score(spec, task, last, diff, workspace, image)
            scores = {f"score_{k}": v for k, v in scores.items()}
    return {
        **asdict(run),
        "resolved_model": last.model,
        "agent_version": last.agent_version,
        "arm_sha": fingerprint(arm),
        "arm_words": words(arm),
        "agent_error": last.is_error,
        "turns": sum(t.turns or 0 for t in traces),
        "cost_usd": last.cost_usd,
        "skills_opened": list(
            dict.fromkeys(s for t in traces for s in t.skills_opened)
        ),
        **{k: sum(t.tokens[k] for t in traces) for k in last.tokens},
        **scores,
    }


def run_all(config_path: Path, adapter: Adapter, limit: int | None = None) -> int:
    """Run whatever is not in results.jsonl yet, so a stopped batch can resume."""
    root = config_path.resolve().parent
    config = tomllib.loads(config_path.read_text())
    results = root / f"{config_path.stem}-results.jsonl"
    rows = (
        [json.loads(x) for x in results.read_text().splitlines()]
        if results.exists()
        else []
    )
    done = {Run(**{k: r[k] for k in Run.__annotations__ if k in r}) for r in rows}
    pending = [r for r in plan(config) if r not in done][:limit]
    for number, run in enumerate(pending, 1):
        print(f"[{number}/{len(pending)}] {run.id}", flush=True)
        row = execute(run, root, config, adapter)
        with results.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
    return len(pending)
