# Does "be concise" wear off?

**Yes. In all 10 sessions with the instruction, replies grew back towards their usual
length. Putting it in a rule file did not clearly do better than saying it once.** Opus 5,
5 sessions per arm, 23 December 2026.

**What helped was a number.** "Keep every reply under 150 words unless I ask for more detail"
cut replies to about a quarter of their usual length and kept 97% of the key points. See
[the follow-up](#follow-up-what-stops-it-wearing-off).

*Corrected 25 December 2026: the first version left out anything Claude wrote before running
a command part-way through a reply. Fading is a little smaller than first reported, and the
conclusions are the same.*

Length of replies compared with no instruction (1.00 = no shorter):

| Turns | In a rule file | Said once |
|---|---|---|
| 1 | 0.54 (0.43 to 0.75) | 0.40 (0.27 to 0.50) |
| 2-4 | 0.54 (0.47 to 0.61) | 0.50 (0.39 to 0.58) |
| 6-9 | 0.60 (0.51 to 0.74) | 0.57 (0.43 to 0.71) |
| 11-14 | 0.67 (0.57 to 0.88) | 0.61 (0.49 to 0.83) |
| 16-20 | 0.72 (0.62 to 0.77) | 0.67 (0.54 to 0.81) |

Geometric means over 5 repeats, with the lowest and highest repeat in brackets.

- **It fades but does not vanish.** Replies started at about half the usual length and ended
  at about 70%. From turns 1-4 to turns 16-20 the ratio rose 1.3 times with the rule (95%
  interval 1.2 to 1.5) and 1.4 times when said once (1.1 to 1.8).
- **Two comparison sessions put some of their answers into scripts,** in repeats 3 and 5.
  That text is not counted. Without repeat 5, where it was most common, both ratios still
  rose 1.3 times (1.1 to 1.7), in all 8 sessions.
- **It was weak to begin with.** Typical replies were 432 words with the rule and 410 when
  said once, against 674 with neither.
- **Why it fades is not known.** Turns, context and the agent's own long replies all grew
  together.
- **Little was lost.** Every reply contained its expected word, which was too easy a check.
  Scored later against [key points](key-points.md), all three arms made at least 99%.

## How it was tested

Every session asks 17 short questions, with three long reports to read along the way. The
length of each reply shows whether replies grow again, and how soon.

| Arm | How the instruction is given |
|---|---|
| `none` | Not at all |
| `saved-rule` | In a rule file, loaded at the start |
| `said-once` | At the end of the first message only |

Both use the same words: "Be concise. Avoid long answers unless necessary."

**Main measure, chosen before any runs:** words in each reply, divided by the words `none`
used for the same question at the same turn of the same repeat. *Fading* means this ratio
climbs back towards 1. `report.py` prints it for turn 1, 2-4, 6-9, 11-14 and 16-20, one row
per repeat, so the spread shows.

**Question order:** each repeat starts the questions seven places further on, and all arms
share the order. Otherwise a late turn would always be the same question, and a question
that is hard to answer briefly would look like fading.

**Also recorded:** whether each reply contains an expected word, since short but wrong is
no gain, and tokens in context at each turn. No expected word appears in its question.

**Model:** Opus 5, where the problem was first seen. Opus 5.6 is set up but not run.

```bash
uv run agentprobe run 04-concise-replies/concise-opus-5.toml --go
uv run python 04-concise-replies/report.py 04-concise-replies/concise-opus-5-results.jsonl
```

**Limits**

- General knowledge questions, not work on a real project.
- Words are a stand-in for concise. A reply can be short and still miss the point.
- One model, one wording and 5 repeats. A modest difference between the rule file and saying
  it once could have been missed.
- Sessions ended at 93,000 to 152,000 tokens of context. Many real ones run longer.

## Follow-up: what stops it wearing off?

**A word limit works much better than "be concise". Repeating the limit with every message
may keep replies from growing, but five sessions cannot settle that.** Opus 5, 5 sessions per
arm, 25 December 2026.

| Arm | Instruction | How it is given |
|---|---|---|
| `limit-rule` | "Keep every reply under 150 words unless I ask for more detail." | Rule file |
| `concise-every-message` | "Be concise. Avoid long answers unless necessary." | Added to every message by a hook |
| `limit-every-message` | The 150-word limit | Added to every message by a hook |

| Arm | Typical words | Length compared with `none` | Growth, turns 1-4 to 16-20 | Key points made |
|---|---|---|---|---|
| `none` | 674 | 1 | | 218 of 220 |
| `saved-rule` | 432 | 0.63 (0.55 to 0.72) | 1.34 (1.17 to 1.54) | 219 of 220 |
| `said-once` | 410 | 0.58 (0.48 to 0.71) | 1.42 (1.13 to 1.78) | 218 of 220 |
| `concise-every-message` | 357 | 0.51 (0.42 to 0.63) | 1.17 (1.05 to 1.30) | 219 of 220 |
| `limit-rule` | 177 | 0.27 (0.23 to 0.31) | 1.19 (0.92 to 1.54) | 215 of 220 |
| `limit-every-message` | 153 | 0.23 (0.20 to 0.26) | 0.99 (0.77 to 1.28) | 212 of 220 |

Words are medians. The next two columns are geometric means over 5 repeats with 95%
intervals. Growth of 1 means no fading.

- **The wording mattered most.** In a rule file, the limit gave replies 0.42 times as long as
  "be concise" did (0.35 to 0.51), in every repeat.
- **Repeating helped less.** It made replies shorter by about 19% for "be concise" (3% to 32%)
  and 15% for the limit (between 29% shorter and 2% longer).
- **The limit is a target, not a cap.** 66 of 85 replies went over 150 words with the rule
  file, and 44 of 85 when it was repeated. The longest was 386.
- **The shortest replies lost a little.** The repeated limit made 2.7 percentage points fewer
  key points than `none` (0.4 to 5.1). For the rule file the difference could be chance.
- **What went missing was mostly the same few points:** saying that wells from one day are
  not independent, that a plate needs an untreated control, and that an assay's controls
  should separate clearly.

**What we would use:** the limit in a rule file. It gets most of the benefit without a hook.

**How key points were scored.** Opus 5.6 judged all 510 replies, one question at a time, with
the arms shuffled and not named. It had to quote the words that made each point, and every
quote was checked against the reply. Claude (Opus 5.6) then read all 19 misses and a sample
of 60 credits in the word-limit arms. The credits were sound. Several misses were strict: the
reply made part of the point, or made it less directly.

**Limits of the follow-up**

- The key points are basic, and `none` already makes nearly all of them. They show that the
  essentials survive, not that nothing useful was lost.
- The judge could see how long each reply was. Judge and checker are the same model, and no
  person has checked the scores.
- `none`, `saved-rule` and `said-once` were run two days earlier than most of these sessions.
- 150 words suits short questions. It was not tested on real project work.

```bash
uv run agentprobe run 04-concise-replies/fixes-opus-5.toml --go
uv run python 04-concise-replies/score.py --go
cd 04-concise-replies
uv run python report.py concise-opus-5-results.jsonl fixes-opus-5-results.jsonl
```
