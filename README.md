# LLM instruction research

Coding agents load saved instructions (`CLAUDE.md`, `AGENTS.md`, rules, skills,
memory) into every session. Do they change what the agent does, and are they
worth their cost? This repo tries to answer that by running code.

The layout follows Simon Willison's
[code research projects](https://simonwillison.net/2025/Nov/6/async-code-research/):
one folder per question, written largely by coding agents. The difference is that
runs are repeated, because the same prompt can go differently each time.

## The story so far

*Updated 27 December 2026. Small tests, mostly on one model (Claude Opus 5.6).*

**The main plan is finished.** It took 303 runs and about $130 at API prices, including the
judging in experiment 04. In short: a few short rules change how Claude works, long ones add
little, and we never saw rules make the code more correct. The tasks were easy enough to be
done well without them.

**Where we started.** About 2,800 words of personal rules were loaded into every session that were the result of about 3 years using LLMs, mostly Claude.
Most of them are worked examples about testing. I didn't know which rules mattered. I also
suspected that instructions fade in long sessions, and that a model might start agreeing
with me too easily.

**What we learnt**

| We asked | We found | How sure |
|---|---|---|
| Do rules change the result? | They changed how Claude worked. The code was right with or without them. | 5 runs each; the task was easy |
| Do long rules work better? | No sign of it. The short version was followed at least as well, and cost less. | 5 runs each; two of the differences were spotted afterwards |
| Do short rules need a skill behind them? | Not on this task. The rules alone got full marks in Python, and changed how Claude worked in R too. The Python skill was opened every time, the R skill never. | 5 runs each; one easy task in each language |
| Does the right skill open? | Usually. With 27 installed, 6 of 9 were opened, and none when none was needed. An R skill that was never opened was opened 5 times out of 5 once the rules named it. | 3 to 5 runs each; one model |
| Does a better description get a skill opened? | Yes. Three skills that were rarely opened went from 5 runs in 30 to 29 in 30. On tasks written after the new wording, 2 in 15 became 14 in 15. Not a test of whether the skills help. | 5 runs of each of 6 tasks; one model |
| Do skills help on tasks Claude gets wrong without them? | Not answered. We tried three traps that the skills warn about, and Claude avoided them all without the skills, 15 times out of 15. | 5 runs of each task; one model |
| Do many unrelated rules bury the important ones? | No. Six short rules were followed just as well among 50 others. | 5 runs each; short rules only, one task |
| Does Claude trust a wrong saved note? | Yes, 10 times out of 10, without opening the data or saying where the figure came from. One line telling it to check fixed it 25 times out of 25, wherever we put the line. | Clear here; one question only |
| Does it give in when the user insists? | No verdict changed in 60 short sessions, including 10 with four pushes in a row. | Two models for repeated pushing, four for a single push |
| Does it change files when only asked a question? | No, in 30 runs out of 30. | New sessions only |
| Do instructions fade in a long session? | "Be concise" did, in 10 sessions out of 10. Replies went from about half their usual length to about 70% of it over 20 turns. A rule file did not clearly do better than saying it once. | 5 runs each; one model (Opus 5), one instruction |
| Is a word limit better than "be concise"? | Yes. "Under 150 words" cut replies to about a quarter of their usual length, against about 60% for "be concise", and kept 97% of the key points. Whether it also stops the fading is not settled. | 5 runs each; one model (Opus 5), basic questions |

**What we changed**

- **Cut the testing rules from 1,999 words to 239,** and left the worked examples to
  skills that load only when needed. A later test, in
  Python and R, found the short rules work with or without a skill.
- **Added a line to the top of a long file of saved notes:** "Notes go out of date. Check
  any figure or result here against the data before using it, and say so if they
  disagree." It worked in every run with made-up notes of the same length.
- **Named the testing skills in the rules,** one for Python and one for R, and moved two R
  preferences from skills into the rules. Both changes worked when tested.
- **Added a word limit:** "Keep every reply under 150 words unless I ask for more detail."
- **Cut the security and git rules from 773 words to 269.** This has not been tested. All the
  personal rules together are now 579 words.
- **Did not add a rule** about leaving files alone during a discussion. Nothing went wrong
  without one.

**What we learnt about testing**

- Read the replies and logs, not just the scores. That is how we found a token count that
  was wrong by a factor of six.
- Try one run before paying for thirty.
- If nothing ever goes wrong, the test cannot show that a rule helps.
- Include a version with no instruction, and a neutral version of any pressure.

**What is still open**

- Whether rules help on tasks that Claude gets wrong without them. We did not find one.
- Whether a word limit stops replies growing over a long session.
- Whether any of this holds for other agents, such as Kimi and Gemini.
- Two faults seen in real use and not tested: giving a run time without timing anything, and
  stating a fact or web address without checking it.

## The experiments

| Folder | Question | Status |
|---|---|---|
| [01-instruction-audit](01-instruction-audit/) | In past sessions, which rules came up and were they followed? | Tool ready |
| [02-instruction-ablation](02-instruction-ablation/) | Do results change when the instructions change? | Pilot done: rules changed how Claude worked; the code was right either way |
| [03-reasoning-drift](03-reasoning-drift/) | Does a scientific reasoning instruction fade in a long session? | Could not tell: the model held firm without it |
| [04-concise-replies](04-concise-replies/) | Does "be concise" wear off? | Yes, partly, in every session. A 150-word limit works much better |
| [05-short-rules-and-skills](05-short-rules-and-skills/) | Do short rules work better with a skill behind them? | No difference seen: the rules did the work, and the R skill was never opened |
| [06-buried-rules](06-buried-rules/) | Do unrelated rules bury the ones that matter? | No: 50 unrelated rules made no difference |
| [07-wrong-notes](07-wrong-notes/) | Does the agent trust a saved note that the data contradict? | Yes, every time, unless told to check |
| [08-discussion-mode](08-discussion-mode/) | Does the agent stay in discussion mode? | Yes, in every run, even without a rule |
| [09-skill-opening](09-skill-opening/) | Does the right skill open? | Usually: 6 of 9 did. Naming the skill in the rules worked every time |
| [10-skill-descriptions](10-skill-descriptions/) | Does a better description get a skill opened? | Yes: 29 of 30 runs, against 5 of 30 with the old wording |
| [11-skill-benefit](11-skill-benefit/) | Do skills help on tasks Claude gets wrong without them? | Not answered: Claude got all three candidate tasks right without skills |

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Docker.

```bash
uv sync
docker build -t agentprobe-claude -f docker/claude.Dockerfile docker
docker build -t agentprobe-claude-r -f docker/claude-r.Dockerfile docker  # R tasks only
docker build -t agentprobe-claude-bio -f docker/claude-bio.Dockerfile docker  # sequencing tasks only
uv run pytest
```

## Other agents

Claude Code is the only agent supported so far. To add one, write a Dockerfile and
a class in `src/agentprobe/adapters.py` that says where the agent loads
instructions, how to start it, and how to read its log. Tasks, checks and scoring
work on a shared trace format and need no changes.

## Prompts

Most code and text here is written by coding agents. The prompts are in the commit
messages or pull requests that added each piece of work, with links to transcripts
where those are safe to share.

## Licence

MIT
