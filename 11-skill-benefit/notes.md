# Notes

- 2026-12-27: No task so far has shown skills or rules making the code more correct, because
  Claude was right without them. This starts by looking for tasks it gets wrong.
- 2026-12-27: The three tasks come from mistakes found when the skills' own examples were run:
  AUC direction, `sample(x)` on one number, and counting reads instead of pairs. The skills
  now warn about all three. Claude may well know them already.
- 2026-12-27: Each prompt gives the situation but not the trap. `answers/` holds a right and
  a wrong answer to each task, and a test checks that the hidden tests tell them apart.
- 2026-12-27: Added `pROC` to the R image, and a new image with featureCounts and samtools.
- 2026-12-27: Baseline: 15 of 15 right, no agent errors, no change of model. The changes and
  the final replies of all 15 runs were read. No task goes on to the comparison.
- Next: tasks that need something Claude cannot know, such as a tool newer than its training.
