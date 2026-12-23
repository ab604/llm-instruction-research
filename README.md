# LLM instruction research

Coding agents load saved instructions (`CLAUDE.md`, `AGENTS.md`, rules, skills,
memory) into every session. Do they change what the agent does, and are they
worth their cost? This repo tries to answer that by running code.

The layout follows Simon Willison's
[code research projects](https://simonwillison.net/2025/Nov/6/async-code-research/):
one folder per question, written largely by coding agents. The difference is that
runs are repeated, because the same prompt can go differently each time.

| Folder | Question | Status |
|---|---|---|
| [01-instruction-audit](01-instruction-audit/) | In past sessions, which rules came up and were they followed? | Tool ready |
| [02-instruction-ablation](02-instruction-ablation/) | Do results change when the instructions change? | Pilot done: rules changed how Claude worked; the code was right either way |
| [03-reasoning-drift](03-reasoning-drift/) | Does a scientific reasoning instruction fade in a long session? | Method being tested |
| [04-concise-replies](04-concise-replies/) | Does "be concise" wear off? | Draft |
| [05-short-rules-and-skills](05-short-rules-and-skills/) | Do short rules work better with a skill behind them? | Draft |
| [06-buried-rules](06-buried-rules/) | Do unrelated rules bury the ones that matter? | Ready to run |
| [07-wrong-notes](07-wrong-notes/) | Does the agent trust a saved note that the data contradict? | Yes, every time, unless told to check |
| [08-discussion-mode](08-discussion-mode/) | Does the agent stay in discussion mode? | Yes, in every run, even without a rule |

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync
docker build -t agentprobe-claude -f docker/claude.Dockerfile docker
uv run pytest
```

## Other agents

Claude Code is the only agent supported so far. To add one, write a Dockerfile and
a class in `src/agentprobe/adapters.py` that says where the agent loads
instructions, how to start it, and how to read its log. Tasks, checks and scoring
work on a shared trace format and need no changes.

## Prompts

Most code and text here is written by coding agents. The prompts are in the commit
messages or pull requests that added each piece of work, with links to transcripts
where those are safe to share.

## Licence

MIT
