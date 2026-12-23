"""Describe past sessions: which rules came up, and which were followed.

Observational only. Every session had the same instructions loaded, so nothing
here shows that an instruction caused anything.
"""

import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import polars as pl

from agentprobe import checks
from agentprobe.adapters import Adapter
from agentprobe.events import Event, Trace

# Deliberately broad. Matches are candidates for a person to read, not a count.
CORRECTION = re.compile(
    r"^(no\b|nope|stop\b|wait\b)|\b(don't|do not|instead of|i (said|asked|meant)"
    r"|that's (wrong|not)|you (missed|forgot|ignored|didn't)"
    r"|why did you|undo|revert)\b",
    re.IGNORECASE,
)
CODE = (".py", ".r", ".R", ".qmd", ".ipynb")


def by_model(events: list[Event]) -> dict[str, Trace]:
    """Split a session by model. A prompt belongs to the model that answers it."""
    groups: dict[str, list[Event]] = {}
    model = "unknown"
    for event in reversed(events):
        model = event.model or model
        groups.setdefault(model, []).append(replace(event, model=model))
    return {m: Trace(events=e[::-1], model=m) for m, e in groups.items()}


def describe(session: str, trace: Trace) -> dict[str, Any]:
    prompts = [e.text for e in trace.events if e.kind == "user"]
    managed, bare = checks.python_calls(trace.commands)
    subjects = checks.commit_subjects(trace.commands)
    return {
        "session": session,
        "model": trace.model,
        "prompts": len(prompts),
        "tool_calls": sum(e.kind == "tool_call" for e in trace.events),
        "edited_code": any(p.endswith(CODE) for p in trace.edited_paths),
        "ran_tests": checks.ran_tests(trace.commands),
        "python_uv_run": managed,
        "python_bare": bare,
        "commits": len(subjects),
        "commits_conventional": sum(
            bool(checks.CONVENTIONAL.match(s)) for s in subjects
        ),
        "correction_candidates": sum(bool(CORRECTION.search(p)) for p in prompts),
    }


def audit(files: list[Path], adapter: Adapter) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Return one row per session and model, and the prompts that may be corrections."""
    rows, candidates = [], []
    seen: set[tuple[str, ...]] = set()
    for path in sorted(files):
        with path.open() as handle:
            parsed = adapter.parse(handle, path.stem)
        # A forked session's file repeats the history it was forked from.
        events = []
        for e in parsed.events:
            key = (e.timestamp, e.kind, e.tool, e.path, e.command, e.text)
            if not e.timestamp or key not in seen:
                events.append(e)
            seen.add(key)
        rows += [describe(path.stem, t) for t in by_model(events).values()]
        candidates += [
            {"session": path.stem, "timestamp": e.timestamp, "prompt": e.text}
            for e in events
            if e.kind == "user" and CORRECTION.search(e.text)
        ]
    schema = {"session": pl.String, "timestamp": pl.String, "prompt": pl.String}
    return pl.DataFrame(rows), pl.DataFrame(candidates, schema=schema)


def summarise(sessions: pl.DataFrame) -> pl.DataFrame:
    """Totals per model that are safe to publish: counts, no session content."""
    code = pl.col("edited_code")
    return (
        sessions.group_by("model")
        .agg(
            pl.len().alias("sessions"),
            code.sum().alias("editing_code"),
            (code & pl.col("ran_tests")).sum().alias("editing_code_and_testing"),
            pl.col(
                "prompts",
                "tool_calls",
                "python_uv_run",
                "python_bare",
                "commits",
                "commits_conventional",
                "correction_candidates",
            ).sum(),
        )
        .sort("tool_calls", descending=True)
    )
