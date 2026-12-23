# Notes

- 2026-12-23: Drafted the design. Waiting for a harder task.
- 2026-12-23: Candidate for the harder task: write a pass/fail gate over a table of model
  diagnostics. The trap is NaN, which can be dropped without a word, so that a failed fit
  passes. This has happened in real work. Hidden tests would feed it NaN, infinity and an
  empty table. Screen it on `none` first.
