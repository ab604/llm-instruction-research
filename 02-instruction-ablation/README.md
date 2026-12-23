# Do results change when the instructions change?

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
