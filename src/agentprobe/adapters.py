"""One adapter per agent. Adding an agent means adding a class here."""

import json
import re
import shutil
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol

from agentprobe.events import Action, Event, Trace


class Adapter(Protocol):
    """What the harness needs to know about an agent."""

    name: str
    image: str  # from docker/<name>.Dockerfile; for R tasks, <image>-r from <name>-r
    credentials: tuple[str, ...]  # variables passed through; any one is enough

    def install(self, arm: Path, home: Path) -> None:
        """Put an arm's instructions where this agent loads a user's own.

        `rules/` and `skills/` load as usual. The text of `every-message.md` must
        reach the agent again with each message the user sends.
        """
        ...

    def command(
        self,
        prompt: str,
        *,
        model: str,
        effort: str,
        max_usd: float,
        session: str | None = None,
        resume: bool = False,
    ) -> list[str]:
        """Command line for one non-interactive turn inside the container.

        Turns that share a session id form one conversation: the first starts it
        and the rest resume it. Without an id, nothing needs to be kept.
        """
        ...

    def parse(self, lines: Iterable[str], session: str = "") -> Trace:
        """Turn the agent's own log format into a Trace."""
        ...


CLAUDE_ACTIONS: dict[str, Action] = {
    "Bash": "shell",
    "Edit": "edit",
    "Write": "edit",
    "NotebookEdit": "edit",
    "Read": "read",
    "Skill": "skill",
}
SKILL_FILE = re.compile(r"skills/([\w-]+)/SKILL\.md")
TOKEN_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
)


class ClaudeCode:
    """Claude Code. Saved sessions and `-p` stream output share a message shape."""

    name = "claude"
    image = "agentprobe-claude"
    credentials = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")

    def install(self, arm: Path, home: Path) -> None:
        for part in ("rules", "skills"):
            if (arm / part).is_dir():
                shutil.copytree(arm / part, home / ".claude" / part)
        if (arm / "every-message.md").exists():
            folder = home / ".claude"
            folder.mkdir(exist_ok=True)
            shutil.copy(arm / "every-message.md", folder)
            # What this hook prints is added to the context beside the user's message.
            hook = {
                "type": "command",
                "command": 'cat "$HOME/.claude/every-message.md"',
            }
            settings = {"hooks": {"UserPromptSubmit": [{"hooks": [hook]}]}}
            (folder / "settings.json").write_text(json.dumps(settings, indent=2))

    def command(
        self,
        prompt: str,
        *,
        model: str,
        effort: str,
        max_usd: float,
        session: str | None = None,
        resume: bool = False,
    ) -> list[str]:
        if session is None:
            memory = "--no-session-persistence"
        else:
            memory = f"--{'resume' if resume else 'session-id'}={session}"
        return [
            "claude",
            "--print",
            prompt,
            "--output-format=stream-json",
            "--verbose",
            f"--model={model}",
            f"--effort={effort}",
            f"--max-budget-usd={max_usd}",
            "--strict-mcp-config",
            # Reasonable only because the container holds nothing but the task.
            "--permission-mode=bypassPermissions",
            memory,
        ]

    def parse(self, lines: Iterable[str], session: str = "") -> Trace:
        events: list[Event] = []
        seen: set[str] = set()
        usage: dict[str, dict[str, Any]] = {}
        result: dict[str, Any] = {}
        model = version = ""
        models: dict[str, None] = {}
        compacted = False
        for line in lines:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("subtype") == "init":
                version = row.get("claude_code_version", "")
                continue
            if row.get("subtype") == "compact_boundary":
                compacted = True
                continue
            if row.get("type") == "result":
                result = row
                continue
            if row.get("type") not in ("user", "assistant"):
                continue
            # A subagent's rows: marked one way when saved, another when streamed.
            if row.get("isSidechain") or row.get("parent_tool_use_id"):
                continue
            # Resumed sessions can repeat earlier rows.
            uuid = row.get("uuid", "")
            if uuid and uuid in seen:
                continue
            seen.add(uuid)
            message = row["message"]
            if row["type"] == "assistant":
                if message.get("model", "<synthetic>") != "<synthetic>":
                    model = message["model"]
                    models[model] = None
                # One message spans several rows and repeats its usage on each.
                usage[message.get("id", uuid)] = message.get("usage") or {}
            new = self._events(row, session or row.get("sessionId", ""))
            if row["type"] == "assistant":
                new = [replace(e, model=model) for e in new]
            events += new
        # Streamed messages carry partial output counts; the final row is complete.
        # Saved sessions have no final row, so add up their messages instead.
        first = next(iter(usage.values()), {})
        totals = [result["usage"]] if result.get("usage") else usage.values()
        return Trace(
            events=events,
            model=model,
            models=tuple(models),
            agent_version=version,
            answer=result.get("result") or "",
            turns=result.get("num_turns"),
            cost_usd=result.get("total_cost_usd"),
            is_error=bool(result.get("is_error")),
            api_failed=result.get("terminal_reason") == "api_error",
            tokens={f: sum(u.get(f) or 0 for u in totals) for f in TOKEN_FIELDS},
            context_tokens=sum(
                first.get(f) or 0 for f in TOKEN_FIELDS if f != "output_tokens"
            ),
            compacted=compacted,
        )

    def _events(self, row: dict[str, Any], session: str) -> list[Event]:
        stamp = row.get("timestamp", "")
        content = row["message"]["content"]
        if row["type"] == "user":
            # Only words a person typed: not tool results, summaries or reminders.
            human = (row.get("origin") or {}).get("kind") == "human"
            if not human or row.get("isMeta") or row.get("isCompactSummary"):
                return []
            if not isinstance(content, str):
                content = "\n".join(
                    b["text"] for b in content if b.get("type") == "text"
                )
            return [Event(session, "user", content, stamp)]
        if isinstance(content, str):
            return [Event(session, "assistant", content, stamp)]
        out = []
        for block in content:
            if block["type"] == "text":
                out.append(Event(session, "assistant", block["text"], stamp))
            elif block["type"] == "tool_use":
                args = block["input"]
                path = args.get("file_path") or args.get("notebook_path") or ""
                command = args.get("command") or ""
                read = SKILL_FILE.search(path or command)
                out.append(
                    Event(
                        session,
                        "tool_call",
                        text=args.get("content") or args.get("new_string") or "",
                        timestamp=stamp,
                        tool=block["name"],
                        action=CLAUDE_ACTIONS.get(block["name"], "other"),
                        path=path,
                        command=command,
                        skill=args.get("skill") or (read[1] if read else ""),
                    )
                )
        return out


ADAPTERS: dict[str, Adapter] = {"claude": ClaudeCode()}
