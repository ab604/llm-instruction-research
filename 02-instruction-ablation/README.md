# Do results change when the instructions change?

**Short answer: the rules changed how Claude worked, but not whether its code was right.
A trimmed version was followed at least as well as the full one, and cost less.**

This is a pilot: 30 runs of two small tasks on one model (Claude Opus 5.6), $3.49 in all.

![Which rules were followed, by run](pilot-rules.png)

- **Some rules made no visible difference here.** With no rules at all, Claude still
  added tests, ran them with `uv run` and compared data frames properly.
- **Others did.** Annotated and parametrized tests appeared only when a rule asked.
- **Shorter may work better.** Testing first and measuring coverage happened in every run
  with the trimmed rules, but not with the full ones. We noticed this after the runs, so
  it needs new ones to confirm it.
- **The task was too easy to test quality.** All 15 solutions were right.
- **"Never used bare Python" failed everywhere** because Claude edited files with a small
  Python script. Its tests always went through `uv run`.

![Cost of each run](pilot-cost.png)

Most of the extra cost is loading the rules when a session starts, so it matters less in
a long session.

| Median cost per run | No rules | Trimmed (1,012 words) | Full (2,772 words) |
|---|---|---|---|
| Coding task | $0.108 | $0.157 | $0.195 |
| Quick question | $0.046 | $0.071 | $0.119 |

Redraw the charts with `uv run --with matplotlib python report.py` in this folder.

## How it works

Each run starts a fresh container holding a small project and one **arm**: a set of
saved instructions, installed where the agent loads a user's own.

| Arm | Contents |
|---|---|
| `none` | No instructions |
| `current` | Your own rules (not committed) |
| `trimmed` | The same, with the longest file cut to its bare rules (not committed) |

| Task | Why it is here | Scored on |
|---|---|---|
| `weighted-mean` | Rules on testing and tooling apply | Hidden tests, and whether each rule was followed |
| `quick-question` | No rule applies, so differences are overhead | Right answer, no files changed |

Every run also records tokens, turns, cost and a hash of the instructions used.

```bash
uv run agentprobe snapshot ~/.claude/rules 02-instruction-ablation/arms/current
uv run agentprobe run 02-instruction-ablation/pilot.toml              # list the runs
export CLAUDE_CODE_OAUTH_TOKEN=...   # from `claude setup-token`; or ANTHROPIC_API_KEY
uv run agentprobe run 02-instruction-ablation/pilot.toml --go --limit 1
uv run agentprobe run 02-instruction-ablation/pilot.toml --go         # resumes
```

**Reading the results**

- A blank score means the rule never came up in that run. It is not a failure.
- Hidden tests measure whether the code works. The other scores measure whether a
  rule was followed. An arm can improve one without the other.
- The pilot is for estimating spread and cost. Five repeats can only show large
  effects.

**Limits**

- The agent has network access and can read the token it was given. The container
  holds nothing else of yours.
- No arm includes skills yet, so `trimmed` tests losing the worked examples outright,
  not moving them into a skill.
- Two small Python tasks say little about long sessions or other languages.
