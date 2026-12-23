# Do unrelated rules bury the ones that matter?

**Status: ready to run. No results yet.**

In the [pilot](../02-instruction-ablation/), a short rule file was followed more often
than a long one on two points, but they differed in wording as well as length. Here the
same six rules appear word for word in every arm, in the middle of 0, 10 or 50 rules
about tools this task never uses.

Scored as in the pilot. The two to watch are `tests_run_first` and `measured_coverage`,
chosen in advance this time.

```bash
uv run agentprobe run 06-buried-rules/buried.toml --go
```

**Limits**

- 50 short rules are still far shorter than the pilot's full rules, which held worked
  examples. No difference here would not clear long examples of blame.
- The six rules are always in the middle, so this says nothing about position.
