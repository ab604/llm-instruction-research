# Notes

- 2026-12-23: Drafted the design. Waiting for a harder task.
- 2026-12-23: Candidate for the harder task: write a pass/fail gate over a table of model
  diagnostics. The trap is NaN, which can be dropped without a word, so that a failed fit
  passes. This has happened in real work. Hidden tests would feed it NaN, infinity and an
  empty table. Screen it on `none` first.
- 2026-12-25: Built the harder task in Python and R: `gate_fits()`, which decides which model
  fits go into a paper. The prompt says every parameter must meet both limits but does not
  mention missing values. The trap comes from counting failures: in polars a null is
  skipped by `sum`, and a NaN ESS is not below the limit. In R, `na.rm = TRUE` does the same.
  - The hidden tests accept a failed fit, an undecided one or an error. They reject only a
    pass, or a fit that vanishes from the table.
  - The rules say to test null and empty inputs, so they have a direct way to help here.
- 2026-12-25: Built an R container: R 4.6.2 with the same Claude Code version as the Python
  one, which is unchanged. A test that loads every package caught a missing system library.
- 2026-12-25: `trimmed-skill` now holds a testing skill for each language, so a run also shows
  whether the right one is opened. Each run records `skills_opened`.
- 2026-12-25: Tested with hand-written good and bad solutions, and with a fake agent from
  start to finish. No model has been run yet. Next: `screen.toml`, 10 runs without rules.
- 2026-12-25: Screened 3 runs without rules, one in R and two in Python, $0.34. All passed, so
  stopped there: the task is too easy to show better code. Each run handled missing values on
  purpose, tested them and told the user. Both Python runs knew that polars puts NaN above
  every number. All three also warned about parameters that are constant by design.
- 2026-12-25: Set up `comparison.toml`, 30 fresh runs, on how Claude works and not on whether
  its code is right. Measures are fixed in `report.py` before any run. The screening logs were
  renamed so that the comparison does not overwrite them.
- 2026-12-25: The rules in both trimmed arms are the snapshot from the pilot. They leave out
  the two rules added to the user's own setup since then.
- 2026-12-25: First repeat of the comparison, 6 runs, $0.97. Read every log. All six are sound.
  - One wrong score: the R run with the skill ran its tests first from a small script, which
    the check did not recognise. Fixed, and that one row was rescored from its log.
  - It then ran the tests but never measured coverage, so that score is right.
  - The skill was available in both runs that had it. It was opened in Python and not in R.
- 2026-12-25: All 30 runs done, $5.00. The credit ran out part-way. The attempt that failed left
  no row, and the last 3 runs were made about two hours later. 30 different runs, no errors,
  same agent version, model and arm contents throughout.
  - Went through the commands of the other 24 runs. The 3 R runs scored as not measuring
    coverage did not do so. One of them had checked that covr was installed.
  - All 20 runs with rules put the tests and the finished code in one command. The check for
    "tests first" is met, but Claude could not have seen the failure before writing the code.
  - The R skill was listed as available in all 5 runs and never opened. This is the reason to
    do the skill-opening test next.
- 2026-12-25: Asked whether R code still follows the skills when they are not opened. Searched
  the changes from all 15 R runs. Rules were followed. Preferences found only in skills
  (`cli_abort()`, `.by`) almost never appeared.
