# Which saved instructions come up, and are they followed?

```bash
uv run agentprobe audit ~/.claude/projects/<project> --out 01-instruction-audit/private
```

Prints counts per model. Writes a table of sessions, and the prompts that might be
corrections, to `private/`. Runs locally and calls no model.

**Limits**

- It cannot show that an instruction caused anything, since every session had the
  same ones. It suggests what to test in `02-instruction-ablation`.
- Correction candidates come from a loose keyword match. Read them; don't count them.
- "Bare" Python calls include projects where `uv run` was not the right tool.
- Sessions can switch model, so results are split by the model that replied.
- Claude Code deletes old sessions (30 days by default; see `cleanupPeriodDays`).
