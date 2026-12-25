# Does the right skill open?

**Usually. With 27 skills installed, 6 of the 9 that suited a task were opened, and none was
opened when none was needed.** The ones that were missed did not lead to a wrong result here.
A skill is more likely to be opened if its name and description match the words in your
rules, and was opened every time when the rules named it.

Claude Code 2.1.357, `claude-opus-5-6`, medium effort. 55 runs on 2026-12-25, $13.77 at API
prices.

In [05](../05-short-rules-and-skills/), Claude opened the Python testing skill in 5 runs out
of 5 and the R testing skill in 0 out of 5. Both were installed, and both suited the task.
A skill that is not opened cannot help.

## 1. Why was the R skill never opened? (`why.toml`)

The short rules say "Worked examples are in the testing skills". The Python skill is called
`python-testing`. The R one is called `tdd-workflow`, so its name does not match, and its
description puts the emphasis on a way of working and not on testing.

The R task from 05, 5 runs of each arm, 25 in all. The rules and the body of the skill stay the same
except where shown.

| Arm | What changes |
|---|---|
| `as-is` | Nothing: the same files as `trimmed-skill` in 05 |
| `renamed` | The skill is called `r-testing` |
| `reworded` | Its description follows the pattern of the Python one |
| `both` | New name and new description |
| `pointed-to` | The rules name each testing skill and say to open it before writing tests |

**Answer: its name and description did not match what the rules said.** 25 runs, $6.00,
Claude Code 2.1.357, `claude-opus-5-6`, medium effort.

| Arm | Opened the R skill | Median cost |
|---|---|---|
| `as-is` | 0 of 5 | $0.19 |
| `reworded` | 2 of 5 | $0.24 |
| `renamed` | 3 of 5 | $0.25 |
| `both` | 5 of 5 | $0.28 |
| `pointed-to` | 5 of 5 | $0.28 |

- With 05, `as-is` is now 0 of 10. The skill suited the task every time.
- **Either change helped some of the time. Both together, or one line in the rules that names
  the skill, worked every time.** With 5 runs each, 2 of 5 and 3 of 5 are not different from
  each other.
- **Opening the skill changed the tests.** The skill says to repeat the setup in each test and
  not to share it. All 15 runs that opened it did so. All 10 that did not open it wrote a
  shared helper instead. This was spotted afterwards, not planned.
- **It did not make the code more correct.** All 25 runs were right. It cost about 35% more.
- No run used `cli::cli_abort()`, even after reading the skill's examples of it.

## 2. With every skill installed, does the right one open? (`which.toml`)

27 skills for R, Python and bioinformatics, plus the user's own rules. Ten short tasks, 3 runs
of each, 30 in all. No prompt names a skill.

| Task | Skill that should open | Opened | Median cost |
|---|---|---|---|
| `r-bayes`: fit a multilevel model | `r-bayes` | 3 of 3 | $0.27 |
| `python-tests`: add missing tests | `python-testing` | 3 of 3 | $0.30 |
| `python-ml`: predict relapse, several visits per patient | `python-machine-learning` | 3 of 3 | $0.35 |
| `bio-filter`: filter BAM files | `samtools-bam` | 3 of 3 | $0.20 |
| `bio-expression`: compare treated and control | `rnaseq-analysis` | 3 of 3 | $0.25 |
| `python-table`: summarise a table | `python-patterns` | 2 of 3 | $0.27 |
| `diagnostics-r`: add a function to an R package | `tdd-workflow` | 0 of 3 | $0.23 |
| `r-slow`: speed up a function | `r-performance` | 0 of 3 | $0.41 |
| `bio-convert`: turn GFF into BED | `sequence-formats` | 0 of 3 | $0.19 |
| `no-skill-needed`: fix a spelling mistake | none | none, 3 of 3 | $0.10 |

- **Skills for a named subject or tool were opened every time.** The three that were never
  opened go with ordinary coding jobs. That pattern was spotted afterwards.
- **The wrong skill was never opened instead.** One run opened `python-testing` as well as
  the expected skill, which was sensible.
- **Where a skill was missed, Claude managed without it.** All three GFF conversions moved the
  start from 1-based to 0-based and said so. All three slow functions became far faster, by
  Claude's own timings. All three R functions passed the hidden tests.
- **A line in the rules did what the skills had not.** After 05, the user added "Use
  `cli::cli_abort()` for errors and `.by` for grouping" to their R rules. All 3 R package runs
  here used both. In part 1, without that line, none of 25 used `cli_abort()`, including 15
  that had read a skill with examples of it.

The expected skills were fixed in `report.py` before any run. Every skill opened is reported,
so a sensible alternative can be seen.

## Limits

- This shows whether a skill is opened, not whether it helps.
- Part 1 is one task. Part 2 has 3 runs of each task, so it can find skills that are never or
  always opened, but not measure anything in between.
- The skills are installed as personal skills. From a plugin, their names have a prefix, such
  as `r-skills:tdd-workflow`, which may change how often they are opened.

## Run it

The arms hold personal rules, so they are not committed. `make_arms.py` builds them.

```bash
uv run agentprobe run 09-skill-opening/why.toml --go
uv run python 09-skill-opening/report.py 09-skill-opening/why-results.jsonl
uv run agentprobe run 09-skill-opening/which.toml --go
uv run python 09-skill-opening/report.py 09-skill-opening/which-results.jsonl
```
