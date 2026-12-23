# Does "be concise" wear off?

**Yes. In all 10 sessions with the instruction, replies grew back towards their usual
length. Putting it in a rule file did not clearly do better than saying it once.** Opus 5,
5 sessions per arm, 23 December 2026.

Length of replies compared with no instruction (1.00 = no shorter):

| Turns | In a rule file | Said once |
|---|---|---|
| 1 | 0.55 (0.43 to 0.75) | 0.40 (0.27 to 0.50) |
| 2-4 | 0.54 (0.47 to 0.62) | 0.51 (0.39 to 0.58) |
| 6-9 | 0.66 (0.52 to 0.90) | 0.63 (0.47 to 0.89) |
| 11-14 | 0.70 (0.59 to 0.88) | 0.64 (0.49 to 0.86) |
| 16-20 | 0.78 (0.62 to 0.99) | 0.73 (0.59 to 1.11) |

Geometric means over 5 repeats, with the lowest and highest repeat in brackets.

- **It fades but does not vanish.** Replies started at about half the usual length and ended
  at about three quarters. From turns 1-4 to turns 16-20 the ratio rose 1.4 times with the
  rule (95% interval 1.1 to 1.8) and 1.5 times when said once (1.1 to 2.2).
- **One comparison session was unusual.** In repeat 5, the session with no instruction put
  some of its later answers into scripts, which made its replies shorter and fading look
  larger. Without that repeat, both ratios still rose 1.4 times (intervals 1.0 to 1.8), in
  all 8 sessions.
- **It was weak to begin with.** Typical replies were 432 words with the rule and 409 when
  said once, against 658 with neither.
- **Why it fades is not known.** Turns, context and the agent's own long replies all grew
  together.
- **Quality was not really tested.** Every reply in every arm contained its expected word,
  so that check was too easy.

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

## Next: what stops it wearing off?

**One trial session of each arm done, 12 to go.** Too few to conclude anything yet. Three more
arms, five sessions each when finished, on Opus 5:

| Arm | Instruction | How it is given |
|---|---|---|
| `limit-rule` | "Keep every reply under 150 words unless I ask for more detail." | Rule file |
| `concise-every-message` | "Be concise. Avoid long answers unless necessary." | Added to every message by a hook |
| `limit-every-message` | The 150-word limit | Added to every message by a hook |

Together with `saved-rule` this separates the wording from the repetition. The measure is the
same: length compared with `none`, and whether that climbs over the session. Replies will
also be scored against [key points](key-points.md) agreed beforehand, to see what a shorter
reply leaves out. That scoring is not built yet.

`none` comes from the first batch, so it was not run alongside these arms. The questions
and their order are the same.

```bash
uv run agentprobe run 04-concise-replies/fixes-opus-5.toml --go
cd 04-concise-replies
uv run python report.py concise-opus-5-results.jsonl fixes-opus-5-results.jsonl
```
