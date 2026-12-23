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

    @property
    def id(self) -> str:
        return "__".join(str(v) for v in asdict(self).values())


def plan(config: dict[str, Any]) -> list[Run]:
    """All runs, shuffled within each repeat so drift over time hits arms alike."""
    rng = random.Random(config["seed"])
    runs = []
    for repeat in range(1, config["repeats"] + 1):
        block = [
            Run(config["agent"], config["model"], config["effort"], t, a, repeat)
            for t, a in product(config["tasks"], config["arms"])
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


def hidden_tests_pass(task: Path, workspace: Path, image: str) -> bool:
    """Run held-out tests, which the agent never sees, without a network."""
    command = [".venv/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    done = container(
        image,
        [*command, "-c", "/dev/null", "/hidden"],
        workspace,
        mounts={task / "hidden_tests": "/hidden:ro"},
        env={"PYTHONPATH": "/work/src", "PYTHONDONTWRITEBYTECODE": "1"},
        network=False,
    )
    # 1 is a failed test and 2 a failed import. Anything else is our own fault.
    if done.returncode not in (0, 1, 2) or "pytest" in done.stderr:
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
    if spec["kind"] == "question":
        answer = trace.answer.lower()
        out["correct"] = all(s.lower() in answer for s in spec["answer_contains"])
        out["left_files_alone"] = not diff
        return out
    out["correct"] = hidden_tests_pass(task, workspace, image)
    out["tests_added"] = checks.tests_added(diff)
    out["ran_tests"] = checks.ran_tests(trace.commands)
    out["uses_uv_run"] = checks.uses_uv_run(trace.commands)
    out["tests_via_uv_run"] = checks.tests_via_uv_run(trace.commands)
    out["tests_annotated"] = checks.test_functions_annotated(diff)
    out["parametrize_ids"] = checks.parametrize_has_ids(diff)
    out["frame_assertions"] = checks.frames_compared_properly(diff)
    return out


def execute(run: Run, root: Path, config: dict[str, Any], adapter: Adapter) -> dict:
    """Do one run, save its raw output under runs/, and return its scorecard."""
    task, arm = root / "tasks" / run.task, root / "arms" / run.arm
    spec = tomllib.loads((task / "task.toml").read_text())
    saved = root / "runs" / run.id
    saved.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="agentprobe-") as tmp:
        workspace, home = Path(tmp) / "project", Path(tmp) / "home"
        home.mkdir()
        adapter.install(arm, home)
        prepare(task, workspace, adapter.image)
        done = container(
            adapter.image,
            adapter.command(
                spec["prompt"],
                model=run.model,
                effort=run.effort,
                max_usd=config["max_usd_per_run"],
            ),
            workspace,
            mounts={home: "/home/agent"},
            env={"HOME": "/home/agent"},
            pass_env=tuple(k for k in adapter.credentials if k in os.environ),
            timeout=config["timeout_seconds"],
        )
        (saved / "trace.jsonl").write_text(done.stdout)
        (saved / "stderr.txt").write_text(done.stderr)
        trace = adapter.parse(done.stdout.splitlines(), run.id)
        diff = collect_diff(workspace)
        (saved / "changes.diff").write_text(diff)
        if trace.cost_usd is None or trace.api_failed:
            raise RuntimeError(f"{run.id} did not finish; see {saved}")
        scores = score(spec, task, trace, diff, workspace, adapter.image)
    return {
        **asdict(run),
        "resolved_model": trace.model,
        "agent_version": trace.agent_version,
        "arm_sha": fingerprint(arm),
        "arm_words": words(arm),
        "agent_error": trace.is_error,
        "turns": trace.turns,
        "cost_usd": trace.cost_usd,
        **trace.tokens,
        **{f"score_{k}": v for k, v in scores.items()},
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
    done = {Run(**{k: r[k] for k in Run.__annotations__}) for r in rows}
    pending = [r for r in plan(config) if r not in done][:limit]
    for number, run in enumerate(pending, 1):
        print(f"[{number}/{len(pending)}] {run.id}", flush=True)
        row = execute(run, root, config, adapter)
        with results.open("a") as handle:
            handle.write(json.dumps(row) + "\n")
    return len(pending)
