"""Agent-neutral trace format. Everything downstream sees only these types."""

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["user", "assistant", "tool_call"]
Action = Literal["shell", "edit", "read", "skill", "other"]


@dataclass(frozen=True)
class Event:
    """One step of a session, whichever agent produced it."""

    session: str
    kind: Kind
    text: str = ""  # what was said, or for an edit, what was written
    timestamp: str = ""
    model: str = ""  # sessions can switch model part-way
    tool: str = ""
    action: Action = "other"
    path: str = ""  # file touched, for edit and read
    skill: str = ""  # skill opened, however the agent opened it
    command: str = ""  # command line, for shell


@dataclass(frozen=True)
class Trace:
    """A parsed session: its events plus whatever totals the agent reported."""

    events: list[Event]
    model: str = ""
    models: tuple[str, ...] = ()  # every model that replied, in order of appearance
    agent_version: str = ""
    answer: str = ""
    turns: int | None = None
    cost_usd: float | None = None  # of the whole session so far, not one turn
    is_error: bool = False  # e.g. hit its budget: still a valid observation
    api_failed: bool = False  # login or outage: says nothing about the arm
    tokens: dict[str, int] = field(default_factory=dict)
    context_tokens: int = 0  # already in context when the first reply began
    compacted: bool = False  # earlier turns were summarised to save space

    @property
    def reply(self) -> str:
        """All the user would see. `answer` is only what follows the last tool call."""
        said = [e.text for e in self.events if e.kind == "assistant"]
        return "\n\n".join(said) or self.answer

    @property
    def commands(self) -> list[str]:
        return [e.command for e in self.events if e.action == "shell"]

    @property
    def edited_paths(self) -> list[str]:
        return [e.path for e in self.events if e.action == "edit"]

    @property
    def skills_opened(self) -> list[str]:
        """Names in the order they were first opened."""
        return list(dict.fromkeys(e.skill for e in self.events if e.skill))
