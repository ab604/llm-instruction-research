# Notes

- 2026-12-23: First design ran the agent on the host under `bwrap`. Ubuntu's AppArmor
  policy blocks that, and `bwrap` exits 1, which looked like a failed hidden test.
  Moved everything into Docker, whose own failures have distinct exit codes.
- 2026-12-23: A logged-out Claude run still ends with a result row and a cost of 0.
  It is now treated as an error and not scored.
- 2026-12-23: Added the `trimmed` arm. Only the testing rules differ from `current`, so
  any difference between the two comes from that file.
