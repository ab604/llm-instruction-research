# Notes

- 2026-12-23: First design ran the agent on the host under `bwrap`. Ubuntu's AppArmor
  policy blocks that, and `bwrap` exits 1, which looked like a failed hidden test.
  Moved everything into Docker, whose own failures have distinct exit codes.
- 2026-12-23: A logged-out Claude run still ends with a result row and a cost of 0.
  It is now treated as an error and not scored.
- 2026-12-23: Added the `trimmed` arm. Only the testing rules differ from `current`, so
  any difference between the two comes from that file.
- 2026-12-23: First paid run (`weighted-mean`, `current`, repeat 1) finished normally:
  3 turns, $0.21. Checking it by hand found two problems, both fixed, and its row was
  rescored from the saved trace and diff.
  - Output tokens were summed from streamed messages, which carry partial counts (400
    against a true 2,309). Totals now come from the final result row.
  - `uses_uv_run` failed because of one bare `python3` script that edited a file, though
    every test ran through `uv run`. It stays as the literal rule; `tests_via_uv_run`
    was added beside it.
- 2026-12-23: Tightened other checks. Installing or searching for pytest no longer counts
  as running it, `timeout` and similar wrappers are seen through, and
  `frame_assertions` is blank unless a test compares whole frames. That last check reads
  text, so it misses a frame first exported to a variable and then compared.
- 2026-12-23: Pilot finished: 30 runs, $3.49, no errors, one model throughout.
  - Hidden tests passed in all 15 code runs, so this task is too easy to show whether
    rules change correctness.
  - Annotations, `parametrize` and one bare `python -c` differed between `none` (0, 0 and
    5 of 5) and both rule arms (5, 5 and 0 of 5 in each).
  - Found by reading traces, not planned: failing test first in 0, 5 and 3 of 5 runs, and
    coverage measured in 0, 5 and 1 of 5, for `none`, `trimmed` and `current`. Treat as a
    lead to test, not a result.
  - Median cost for `none`, `trimmed`, `current`: $0.108, $0.157, $0.195 on the code task
    and $0.046, $0.071, $0.119 on the question. No ranges overlap.
- 2026-12-23: Added `tests_run_first` and `measured_coverage` to the scorecard and filled
  them in for the 15 code runs from the saved traces. They match the reading by hand.
  They were chosen after seeing these runs, so only new runs can confirm the difference.
