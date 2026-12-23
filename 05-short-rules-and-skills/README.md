# Do short rules work better with a skill behind them?

**Status: draft. It needs a harder coding task first.**

The [pilot](../02-instruction-ablation/) found short rules did at least as well as long
ones, but had no skill holding the worked examples that were cut. This adds that arm.

| Arm | Contents |
|---|---|
| `none` | No instructions |
| `trimmed` | Short rules (not committed) |
| `trimmed-skill` | The same, plus a `python-testing` skill (not committed) |

**Measures:** hidden tests, the pilot's scorecard, cost, and whether the skill was opened.
If it is never opened, the two trimmed arms are the same test.

**The harder task** must be one that some runs without rules fail, or there is no room to
see better code. Try candidates on `none` only, keep one that passes in roughly 2 to 4 of
5 runs, then use fresh runs for the comparison.
