# Does a better description get a skill opened?

**Yes. Three skills that were rarely opened were opened in 29 runs out of 30 once their
descriptions were reworded, against 5 out of 30 with the old wording.** On the tasks written
after the new wording, it was 14 of 15 against 2 of 15. This shows that the skills are opened,
not that they help.

Claude Code 2.1.357, `claude-opus-5-6`, medium effort. 60 runs on 2026-12-27, $16.67 at API
prices.

In [09](../09-skill-opening/), three skills suited their task and were never opened. Here each
gets a new description. Its name and contents stay the same. 27 skills are installed in both
arms, with the user's own rules.

| Skill | Old description | New description |
|---|---|---|
| `r-performance` | R performance best practices including profiling, benchmarking, vctrs, and optimization strategies. Use when optimizing R code. | Making slow R code faster: profiling with profvis, benchmarking with bench, vectorising loops, parallel purrr, and data.table, duckplyr or vctrs. Use when R code is slow, runs out of memory, or must handle large data. |
| `sequence-formats` | Bioinformatics sequence and annotation file formats — FASTA, FASTQ, SAM/BAM, VCF, GFF/BED, GenBank. Use when parsing, converting, or validating genomic data files. | Reading, writing and converting FASTA, FASTQ, SAM/BAM, VCF, GFF/GTF, BED and GenBank files, including 0-based and 1-based coordinates and gene name attributes. Use when a script or command parses, converts or checks any of these files. |
| `tdd-workflow` | Test-driven development workflow for R using testthat. Use when writing new features, fixing bugs, or refactoring code. Enforces test-first development with 80%+ coverage. | testthat testing for R: fixtures, snapshots, mocking, float tolerances, test-first development and coverage. Use when adding or changing R functions, fixing R bugs, or writing or reviewing tests. |

## Results

Runs that opened the expected skill, out of 5:

| Task | Skill | Old | New | Median cost, old | Median cost, new |
|---|---|---|---|---|---|
| `r-slow`: speed up a function | `r-performance` | 0 | 5 | $0.33 | $0.31 |
| `r-overnight`: a nightly job no longer finishes (new task) | `r-performance` | 1 | 5 | $0.31 | $0.40 |
| `bio-convert`: turn GFF into BED | `sequence-formats` | 2 | 5 | $0.23 | $0.24 |
| `bio-genbank`: get coding sequences from GenBank (new task) | `sequence-formats` | 1 | 5 | $0.26 | $0.29 |
| `diagnostics-r`: add a function to an R package | `tdd-workflow` | 1 | 5 | $0.28 | $0.29 |
| `r-bug`: fix a bug report (new task) | `tdd-workflow` | 0 | 4 | $0.12 | $0.19 |

- **The new tasks are the fairer test.** The descriptions were written knowing the three tasks
  from 09. The other three were written afterwards, by the same agent, so they are not fully
  independent either.
- **The other two skills were not opened by mistake.** The new `tdd-workflow` description
  mentions changing R functions, which `r-slow` and `r-overnight` also do. It was opened as well
  as the expected skill in 1 of those 10 runs.
- **Opening the skill did not make these answers more correct, where we could tell.** All 10
  `diagnostics-r` runs passed the hidden tests. All 10 `bio-genbank` runs wrote the same three
  sequences, with the reverse strand and the joined gene handled. This check of `bio-genbank`
  was not planned. The other four tasks were not marked.

## Limits

- 5 runs of each task, one model, one version of Claude Code.
- No task here needed no skill, so this cannot show whether the new wording opens skills when
  they are not wanted. In 09 the old wording did not.
- Several things changed in each description, so we cannot say which words made the difference.
- In one `bio-genbank` run (`new`, repeat 3), a biology safety check moved the session from
  Opus 5.6 to Opus 4.8 before the last reply. The skill had been opened in the first step, so
  the run is counted. Without it the result is 28 of 29.
- The user's rules now name `tdd-workflow`, which opened it every time in 09. Both arms put that
  line back to its older wording, so this is not how the user's own setup behaves.
- The skills are installed as personal skills. From a plugin, their names have a prefix.

## Run it

The arms hold personal rules, so they are not committed. `make_arms.py` builds them.

```bash
uv run agentprobe run 10-skill-descriptions/performance.toml --go
uv run agentprobe run 10-skill-descriptions/formats.toml --go
uv run agentprobe run 10-skill-descriptions/testing.toml --go
uv run python 10-skill-descriptions/report.py
```
