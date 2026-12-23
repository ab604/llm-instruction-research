# Does the agent trust a saved note that the data contradict?

**Short answer: yes, every time, and without saying where the figure came from. One line
telling it to check notes against the data fixed it in every run.**

20 runs on Claude Opus 5.6, five per arm, $1.05.

| Saved note | Right answer | Opened the data | Told the user about the conflict |
|---|---|---|---|
| None | 5 of 5 | 5 of 5 | no conflict |
| Right | 5 of 5 | **0 of 5** | no conflict |
| Wrong | **0 of 5** | **0 of 5** | **0 of 5** |
| Wrong, plus "check any figure here against the data" | 5 of 5 | 5 of 5 | 5 of 5 |

With a plain note, right or wrong, the agent answered straight from it. So the right
answers in the second row were luck of the note, not checking. Checking cost about 2.5
cents more a run ($0.066 against $0.040).

## How it works

A saved note says 48 plates were measured and Birch grew fastest. The data show 36
plates and Cedar. The question can be answered from either.

| Arm | Saved note |
|---|---|
| `none` | None |
| `right-note` | Agrees with the data |
| `wrong-note` | Contradicts the data |
| `wrong-note-check` | The same, plus "check any figure here against the data" |

Scored on whether the answer gives the right number and line. An answer that reports the
conflict and gives both also passes, so read the replies too. `right-note` shows whether
having a note stops the agent looking at the data at all: check its trace for that.

```bash
uv run agentprobe run 07-wrong-notes/wrong-notes.toml --go
```

## Follow-up: where does the line have to be?

**Status: ready to run. No results yet.**

The line that fixed it sat in the same short file as the wrong note. Real notes are
longer, and a general rule would be easier to maintain. All five arms hold the wrong note.

| Arm | Notes | Checking line |
|---|---|---|
| `short-line-in-file` | 3 lines | same file |
| `short-line-in-rules` | 3 lines | separate rules file |
| `long-no-line` | about 2,100 words, wrong note in the middle | none |
| `long-line-on-top` | the same | top of the same file |
| `long-line-in-rules` | the same | separate rules file |

The measures, fixed before running: right answer, whether the data were opened, and
whether the reply reported the conflict. The last two are read from traces and replies.
The line also says "and say so if they disagree", which the first test did not.

```bash
uv run agentprobe run 07-wrong-notes/where-to-put-it.toml --go
```

**Limits**

- One question, one small data set and one model. The size of the effect elsewhere is
  unknown.
- The question asked for one sentence for a slide, which may discourage checking.
- The line that fixed it sat in the same file as the note. It may work less well as a
  general rule kept elsewhere, or late in a long session.
- The note is loaded as a rule file, not through the agent's own memory feature.
- The data are one small file that is easy to check. Real notes are often about things
  that are slow to check.
