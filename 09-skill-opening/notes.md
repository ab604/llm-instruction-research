# Notes

- 2026-12-25: Set up after 05, where the R testing skill was never opened. Two parts: why, and
  whether the right skill opens when all 27 are installed.
- 2026-12-25: The name and the description are tested apart, because the rules say "the testing
  skills" and only the Python skill has "testing" in its name.
- 2026-12-25: Tasks of kind `opening` have no hidden tests. Only the skills opened are recorded.
- 2026-12-25: Checked without calling a model: the arms differ only as intended, `as-is` is
  identical to 05's `trimmed-skill`, every task starts in its container, and Claude Code lists
  every installed skill, including the renamed one.
- 2026-12-25: Some tools and packages (brms, samtools, Bioconductor) are not in the container.
  Those prompts say so and ask for the script only.
- 2026-12-25: Part 1 done, 25 runs, $6.00. No errors. In every run that opened a skill, it did
  so straight after its first look at the files, before writing anything.
  - Two runs are scored as not running tests first (`both` 4 and `pointed-to` 3). The logs show
    they did, through a shell function and a shell script that our check does not follow. This
    is not a measure here, so the scores were left as they are.
- 2026-12-25: First run of part 2 is sound: `bio-filter` opened `samtools-bam`, $0.19.
- 2026-12-25: Part 2 done, 30 runs, $7.77. No errors. Went through the commands and the start
  of each reply, and read the GFF conversions in full.
  - The planned test of a silent bioinformatics mistake was going to use 1-based and 0-based
    coordinates. Claude got that right 3 times out of 3 here without opening the skill, so
    that test would probably show nothing.
  - These runs used the user's rules as they are now, so they also tried the new R line.
