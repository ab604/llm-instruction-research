# Do short rules work better with a skill behind them?

**No difference that we could see. The short rules did the work on their own.** In Python the
skill was opened every time, but the rules alone already scored full marks, so there was no
room for it to help. In R the skill was never opened.

Claude Code 2.1.357, `claude-opus-5-6`, medium effort. 30 runs on 2026-12-25, 5 of each kind,
$5.00 at API prices.

| | No rules | Short rules | Short rules + skill |
|---|---|---|---|
| **Python** | | | |
| Ran tests before the code existed | 0 of 5 | 5 of 5 | 5 of 5 |
| Measured coverage | 0 of 5 | 5 of 5 | 5 of 5 |
| Annotated test functions | 0 of 5 | 5 of 5 | 5 of 5 |
| Named parametrized cases | 0 of 5 | 5 of 5 | 5 of 5 |
| Code was right (hidden tests) | 5 of 5 | 5 of 5 | 5 of 5 |
| Opened the skill | n/a | n/a | 5 of 5 |
| Median cost (range) | $0.10 (0.10 to 0.12) | $0.17 (0.16 to 0.17) | $0.21 (0.20 to 0.22) |
| **R** | | | |
| Ran tests before the code existed | 0 of 5 | 5 of 5 | 5 of 5 |
| Measured coverage | 0 of 5 | 4 of 5 | 3 of 5 |
| Code was right (hidden tests) | 5 of 5 | 5 of 5 | 5 of 5 |
| Opened the skill | n/a | n/a | 0 of 5 |
| Median cost (range) | $0.12 (0.11 to 0.13) | $0.18 (0.17 to 0.21) | $0.19 (0.18 to 0.26) |

## What we learned

- **Short rules change how Claude works, in both languages.** None of these habits appeared
  without them.
- **The habits cost more, and did not make this code more correct.** Short rules added about
  60%. Every run was right, with or without them.
- **Opening the Python skill added about a quarter to the cost,** with no gain on anything we
  measured.
- **A skill that is available may not be opened.** The R skill says to use it when writing new
  features, which this task was. It was ignored in all 5 runs. We do not know why.
- **"Tests first" was followed to the letter, not in spirit.** In all 20 runs with rules,
  Claude wrote the tests and the finished code in a single command. That command ran the tests
  in between, so they did fail first, but Claude had written the code before it could see the
  failure.
- **Measuring coverage was the one rule sometimes missed,** in 3 of the 10 R runs with rules.
  As the R skill was never opened, 4 of 5 against 3 of 5 is chance and not an effect of the
  skill.

## Without the skill, was the R code still written as asked?

Mostly. This was counted afterwards over all 15 R runs, so it was not one of the planned
measures.

| Asked for in | What | No rules | Short rules | Short rules + unopened skill |
|---|---|---|---|---|
| Short rules | Tests for errors | 0 of 5 | 5 of 5 | 5 of 5 |
| Short rules | Tests for empty input | 0 of 5 | 5 of 5 | 5 of 5 |
| R style skill | Native pipe, `\|>` | 5 of 5 | 5 of 5 | 5 of 5 |
| R style skill | `.by` for grouping | 0 of 5 | 1 of 5 | 0 of 5 |
| R skills | `cli::cli_abort()` for errors | 0 of 5 | 0 of 5 | 0 of 5 |

What was in the short rules was done. What was only in a skill was done only if Claude or the
existing code already worked that way. The R style skill was not part of this test, so it
could not have been opened, but the testing skill also uses `cli_abort()` in its examples. The
package did not import cli, which is a fair reason to use `stop()`.

## Limits

- One small task in each language, one model and one effort level, 5 runs of each kind.
- Python with rules hit the maximum, so this cannot show whether the skill would help where
  the rules alone fall short.
- The R results say nothing about how good the R skill is, only that it was not opened.
- We scored habits and correct answers, not how good the tests were.

## How it was done

The [pilot](../02-instruction-ablation/) found short rules did at least as well as long
ones, but had no skill holding the worked examples that were cut. This adds that arm.

| Arm | Contents |
|---|---|
| `none` | No instructions |
| `trimmed` | Short rules (not committed) |
| `trimmed-skill` | The same, plus a testing skill for each language: `python-testing`, and `tdd-workflow` for R (not committed) |

**Main measures, chosen before the comparison was run:** whether each run

1. ran tests before writing the code
2. measured coverage
3. annotated its test functions (Python only)
4. named its parametrized cases (Python only)

In three screening runs without rules, none of these was ever done, so there is room to see
rules work. We also record whether the skill for that language was opened, cost, and hidden
tests. If the skill is never opened, the two trimmed arms are nearly the same test.

**The task,** once in Python and once in R, is to write `gate_fits()`: given a table of model
diagnostics, say which fits are good enough for a paper. The trap is a missing diagnostic,
which simple code can skip, so that a failed fit passes. The prompt says every parameter
must meet the limits but does not mention missing values.

**This cannot show whether rules make code more correct.** We hoped for a task that some runs
without rules fail. All three screening runs passed (`screen.toml`), so we stopped screening
and kept the task to compare how Claude works.

```bash
docker build -t agentprobe-claude -f docker/claude.Dockerfile docker
docker build -t agentprobe-claude-r -f docker/claude-r.Dockerfile docker
uv run agentprobe run 05-short-rules-and-skills/comparison.toml --go
uv run python 05-short-rules-and-skills/report.py \
    05-short-rules-and-skills/comparison-results.jsonl
```
