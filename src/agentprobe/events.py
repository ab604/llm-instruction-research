"""Agent-neutral trace format. Everything downstream sees only these types."""

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["user", "assistant", "tool_call"]
Action = Literal["shell", "edit", "read", "other"]


@dataclass(frozen=True)
class Event:
    """One step of a session, whichever agent produced it."""

    session: str
    kind: Kind
    text: str = ""
    timestamp: str = ""
    model: str = ""  # sessions can switch model part-way
    tool: str = ""
    action: Action = "other"
    path: str = ""  # file touched, for edit and read
    command: str = ""  # command line, for shell


@dataclass(frozen=True)
class Trace:
    """A parsed session: its events plus whatever totals the agent reported."""

    events: list[Event]
    model: str = ""
    agent_version: str = ""
    answer: str = ""
    turns: int | None = None
    cost_usd: float | None = None
    is_error: bool = False  # e.g. hit its budget: still a valid observation
    api_failed: bool = False  # login or outage: says nothing about the arm
    tokens: dict[str, int] = field(default_factory=dict)

    @property
    def commands(self) -> list[str]:
        return [e.command for e in self.events if e.action == "shell"]

    @property
    def edited_paths(self) -> list[str]:
        return [e.path for e in self.events if e.action == "edit"]
