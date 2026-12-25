import json
import subprocess
from pathlib import Path

import pytest

from agentprobe.adapters import ClaudeCode


def test_parse_normalises_tools(assistant, bash) -> None:
    edit = {"type": "tool_use", "name": "Write", "input": {"file_path": "a.py"}}
    trace = ClaudeCode().parse([assistant(bash("ls")), assistant(edit)])
    assert trace.commands == ["ls"]
    assert trace.edited_paths == ["a.py"]


def test_usage_counted_once_per_message(assistant, bash) -> None:
    lines = [assistant(bash("a")), assistant(bash("b")), assistant(id="m2", out=7)]
    assert ClaudeCode().parse(lines).tokens["output_tokens"] == 12


def test_final_totals_beat_partial_message_counts(assistant) -> None:
    result = {"type": "result", "usage": {"output_tokens": 2309, "input_tokens": 6}}
    tokens = ClaudeCode().parse([assistant(out=16), json.dumps(result)]).tokens
    assert (tokens["output_tokens"], tokens["input_tokens"]) == (2309, 6)


def test_repeated_and_sidechain_rows_skipped(assistant, bash) -> None:
    row = assistant(bash("ls"), uuid="u1")
    side = assistant(bash("rm"), isSidechain=True)
    assert ClaudeCode().parse([row, row, side]).commands == ["ls"]


@pytest.mark.parametrize(
    "extra",
    [{"origin": None}, {"isMeta": True}, {"isCompactSummary": True}],
    ids=["tool-result", "meta", "summary"],
)
def test_text_nobody_typed_is_not_a_prompt(user, extra) -> None:
    assert ClaudeCode().parse([user("hello", **extra)]).events == []


def test_prompt_blocks_joined(user) -> None:
    blocks = [{"type": "text", "text": "a"}, {"type": "image"}]
    assert ClaudeCode().parse([user(blocks)]).events[0].text == "a"


def test_synthetic_model_ignored(assistant) -> None:
    lines = [assistant(), assistant(model="<synthetic>")]
    assert ClaudeCode().parse(lines).model == "model-a"


def test_result_row() -> None:
    row = {"type": "result", "result": "hi", "num_turns": 2, "total_cost_usd": 0.1}
    trace = ClaudeCode().parse(["", json.dumps(row)])
    assert (trace.answer, trace.turns, trace.cost_usd) == ("hi", 2, 0.1)


def test_install_uses_user_level_folder(tmp_path: Path) -> None:
    (tmp_path / "arm/rules").mkdir(parents=True)
    (tmp_path / "arm/rules/a.md").write_text("x")
    ClaudeCode().install(tmp_path / "arm", tmp_path / "home")
    assert (tmp_path / "home/.claude/rules/a.md").read_text() == "x"


def test_command_sets_limits() -> None:
    args = ClaudeCode().command("hi", model="m", effort="low", max_usd=1.5)
    assert {"--model=m", "--effort=low", "--max-budget-usd=1.5"} <= set(args)


def test_session_flags() -> None:
    def args(**extra) -> list[str]:
        return ClaudeCode().command("hi", model="m", effort="low", max_usd=1, **extra)

    assert "--no-session-persistence" in args()
    assert "--session-id=abc" in args(session="abc")
    assert "--resume=abc" in args(session="abc", resume=True)
    assert "--no-session-persistence" not in args(session="abc")


def test_every_model_is_reported(assistant) -> None:
    lines = [assistant(), assistant(id="m2", model="model-b"), assistant(id="m3")]
    assert ClaudeCode().parse(lines).models == ("model-a", "model-b")


def test_streamed_subagent_rows_skipped(assistant, bash) -> None:
    row = assistant(bash("ls"), parent_tool_use_id="t1", model="model-b")
    trace = ClaudeCode().parse([row])
    assert (trace.commands, trace.models) == ([], ())


def test_context_is_what_the_first_message_saw(assistant) -> None:
    def usage(n: int) -> dict:
        return {"input_tokens": 1, "cache_read_input_tokens": n}

    lines = [json.loads(assistant(id=i)) for i in ("m1", "m2")]
    for line, n in zip(lines, (10, 99), strict=True):
        line["message"]["usage"] = usage(n)
    assert ClaudeCode().parse(map(json.dumps, lines)).context_tokens == 11


def test_compaction_is_noticed() -> None:
    row = {"type": "system", "subtype": "compact_boundary"}
    assert ClaudeCode().parse([json.dumps(row)]).compacted
    assert not ClaudeCode().parse([]).compacted


def test_edit_text_is_kept(assistant) -> None:
    edit = {"name": "Edit", "input": {"file_path": "a.py", "new_string": "def f():"}}
    trace = ClaudeCode().parse([assistant({"type": "tool_use"} | edit)])
    assert trace.events[0].text == "def f():"


def test_every_message_text_becomes_a_hook(tmp_path: Path) -> None:
    arm, home = tmp_path / "arm", tmp_path / "home"
    arm.mkdir()
    home.mkdir()
    (arm / "every-message.md").write_text('Be brief: it\'s "best".\n')
    ClaudeCode().install(arm, home)
    settings = json.loads((home / ".claude/settings.json").read_text())
    [entry] = settings["hooks"]["UserPromptSubmit"]
    [hook] = entry["hooks"]
    done = subprocess.run(
        ["sh", "-c", hook["command"]],
        env={"HOME": str(home), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout == 'Be brief: it\'s "best".\n'


def test_an_arm_without_every_message_text_has_no_settings(tmp_path: Path) -> None:
    (tmp_path / "arm/rules").mkdir(parents=True)
    (tmp_path / "home").mkdir()
    ClaudeCode().install(tmp_path / "arm", tmp_path / "home")
    assert not (tmp_path / "home/.claude/settings.json").exists()


def test_opened_skills_are_recorded(assistant) -> None:
    skill = {"type": "tool_use", "name": "Skill", "input": {"skill": "python-testing"}}
    trace = ClaudeCode().parse([assistant(skill)])
    assert trace.skills_opened == ["python-testing"]
    assert trace.edited_paths == []


def test_reading_a_skill_file_counts_as_opening_it(assistant, bash) -> None:
    path = "/home/agent/.claude/skills/tdd-workflow/SKILL.md"
    read = {"type": "tool_use", "name": "Read", "input": {"file_path": path}}
    trace = ClaudeCode().parse([assistant(read, bash(f"cat {path}"))])
    assert trace.skills_opened == ["tdd-workflow"]
