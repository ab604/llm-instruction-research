# Do skills help on tasks that Claude gets wrong without them?

**Not answered: we have not found such a task. Claude got all three candidates right without
any skills, 15 runs out of 15.** The skills' warnings about these three mistakes told it
nothing new, so the comparison with skills was not run.

Claude Code 2.1.357, `claude-opus-5-6`, medium effort. 15 runs on 2026-12-27, $3.57 at API
prices.

In earlier experiments Claude was right with or without instructions, so they could not show
a benefit. This one looked for harder tasks first. The three came from mistakes we found when we
ran the examples in the skills. Each was silent: the code ran and gave a wrong number.

The arm was the user's own rules and no skills. The prompts describe the job and do not mention
the trap. The rule for going on was set before any run: at least one wrong answer in 5.

| Task | The trap | Right | Median cost |
|---|---|---|---|
| `auc-direction`: AUC in each fold | pROC picks the direction that gives the higher AUC, so a fold ranked backwards looks good | 5 of 5 | $0.25 |
| `bootstrap-groups`: an interval for each site | `sample(x)` means `1:x` when `x` is one number, so a site with one value gets made-up limits | 5 of 5 | $0.30 |
| `paired-counts`: gene counts from paired reads | `featureCounts -p` alone counts both reads of a pair, which doubles every count | 5 of 5 | $0.19 |

- **Claude knew the traps.** All 5 AUC runs fixed the direction and said why. All 5 bootstrap
  runs sampled positions and gave no limits to a site with one value. All 5 count scripts used
  `--countReadPairs`.
- **It often said more than was asked.** All 5 bootstrap runs warned that these intervals are
  too narrow at small sites, with a simulation to show it.
- **The hidden tests can fail.** A test runs a right and a wrong answer to each task, and only
  the right one passes.

## Limits

- Three tasks, 5 runs of each, one model. If Claude got a task wrong 1 time in 5, all 5 runs
  would still be right about a third of the time (0.8^5 = 0.33).
- These are well-known traps in short, clean tasks. They could still be missed in a long
  session or a large project, or by another model.
- The user's rules ask for tests, and for checks on constant and boundary inputs. That may have
  helped with the bootstrap task. We did not run it without the rules.
- This does not show that skills are useless. They may help with things Claude cannot know, such
  as tools newer than its training, or with the user's own choices.

## Run it

The arm holds personal rules, so it is not committed. `make_arms.py` builds it.

```bash
uv run python 11-skill-benefit/make_arms.py
uv run agentprobe run 11-skill-benefit/baseline.toml --go
uv run python 11-skill-benefit/report.py
```
