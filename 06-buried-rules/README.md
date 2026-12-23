# Do unrelated rules bury the ones that matter?

**Short answer: no. Six rules that mattered were followed just as well among 50 unrelated
ones as on their own.**

15 runs on Claude Opus 5.6, $1.97.

| Rule | 0 extra rules | 10 extra | 50 extra |
|---|---|---|---|
| Ran a failing test first | 5 of 5 | 5 of 5 | 5 of 5 |
| Measured coverage | 5 of 5 | 5 of 5 | 5 of 5 |
| Annotated test functions | 5 of 5 | 5 of 5 | 4 of 4 * |
| Gave `parametrize` its `ids=` | 5 of 5 | 5 of 5 | 5 of 5 |
| Ran tests through `uv run` | 5 of 5 | 5 of 5 | 5 of 5 |
| Compared frames properly | 5 of 5 | 5 of 5 | 5 of 5 |
| Median cost | $0.133 | $0.133 | $0.131 |

\* The check could not read the test signature in one run.

The code was right in all 15 runs. In the pilot, the full rules led to a failing test
first in only 3 of 5 runs and coverage in 1 of 5. The number of rules does not seem to
explain that. Nor does wording look likely: the pilot's trimmed rules also state coverage
as a standard ("At least 80%") and were followed every time. The main suspect left is the
long worked examples, which no test has isolated yet.

## How it works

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
