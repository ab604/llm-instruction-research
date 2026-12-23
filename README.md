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
| [02-instruction-ablation](02-instruction-ablation/) | Do results change when the instructions change? | Pilot ready, not run |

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
