# Notes

- 2026-12-23: Drafted. Prompted by a real session in which a request for concise
  answers had to be repeated seven prompts later.
- 2026-12-23: Measured the real session behind this. After the request, replies went 83,
  253, 260, 290, 172, 331, 774 words, then the user complained. After that, 70 and 292. So
  it wore off within a turn or so, with context only going from 91,000 to 118,000 tokens.
  It was Opus 5, not 5.6, and the longest reply was to an open "step me through" question.
- 2026-12-23: So changed the draft: test Opus 5 as well, swap some definitions for open
  questions, and report turns 2-4 separately from turn 1.
- 2026-12-23: Several expected words were in their own question ("What is a batch
  effect?"), so an echo would have passed. `agentprobe` now refuses such a task.
- 2026-12-23: Questions now move round between repeats, so turn and question are not mixed
  up. Built the `series` task and `report.py`. Tested with a fake agent and made-up
  results only.
- 2026-12-23: Estimated cost from prices fitted to earlier runs: about $1.40 a session on
  Opus 5.6 and $2.10 on Opus 5, so roughly $20 and $30 for 15. A guess until one has run.
- 2026-12-23: Trial, one `saved-rule` session on Opus 5, $1.23 (`trial-results.jsonl`). It
  ran to the end as one session and every expected word was found. Reading the replies
  showed two faults in the task, now fixed, so this run is not part of the results:
  - Asked only for the duty leads, the agent searched reports 2 and 3 instead of reading
    them. Context ended at 43,000 tokens, not 100,000. It now has to summarise each day.
  - "My two freezers..." sent it into the reports to analyse freezer data. Replaced with a
    question the files say nothing about.
- 2026-12-23: Even with the rule loaded, the median scored reply in the trial was 386
  words. Whether that is shorter than with no rule needs the `none` arm.
- 2026-12-23: First repeat of the fixed task on Opus 5: one session per arm, $9.15. Read 21
  of the 60 replies, seven turns in every arm. They are real answers, word counts match
  them, all three reports were read in full, and context ended at 108,000 to 129,000
  tokens. Task left as it is, so these three count towards the results.
  - `none` had a median of 715 words, so there is plenty to shorten.
  - Every expected word was found in every arm. With replies this long that check is too
    easy to say much about quality.
  - Agents sometimes ran a small simulation before answering (turns 6, 14, 18). Only the
    final answer is counted; text before it was at most 133 words.
  - Cost was $2.26 to $3.63 a session, not the $2.10 estimated. The other 12 should be
    about $37.
- 2026-12-23: All 15 Opus 5 sessions done, $48.50 at API prices. A plan limit stopped the
  batch once. That was treated as an error and the session was rerun.
  - After one repeat, "said once" looked as if it faded faster. Over five it did not: it was
    the shorter of the two at turns 16-20 in three repeats out of five.
  - Next idea: a specific word limit, and repeating the instruction with every message
    through a hook, tested apart and together. Needs a better quality check first: two or
    three key points per question.
- 2026-12-23: Two `none` sessions (repeats 3 and 5) wrote scripts into the project, so some
  of the answer was not in the reply. Next time, count sessions with new files separately
  or ask for answers in the reply only.
- 2026-12-23: Built the three follow-up arms. An arm's `every-message.md` is sent again with
  each message, for Claude Code through a `UserPromptSubmit` hook. Checked in the container
  without logging in: the hook ran on the first message and on a resumed one, and its text
  was in the request.
- 2026-12-23: Trial of the three follow-up arms, one session each, $6.06. Read every reply
  from the two word-limit arms and six from the other. No faults found, so these count.
  - Median scored reply: 177 words for `limit-rule`, 173 for `limit-every-message`, 359 for
    `concise-every-message`. `none` was 658 over its five sessions.
  - The limit was treated as a rough target: 29 of 34 scored replies went over 150 words, the
    longest 227.
  - In both limit arms, later replies were somewhat longer than early ones. One session
    each, so this may be chance. Watch it in the full set.
  - With one session each, repeating the limit did no better than the rule file. That was not
    what I expected.
  - The reminder reached the agent: turn 1 context was about 30 tokens above `none` in both
    repeated arms. The saved logs do not show hooks, so later turns rest on the container
    check.
  - Several replies remarked that the reports hold no experiments, and one session said they
    look generated. Those are reading turns, which are not scored.
