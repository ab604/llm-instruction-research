# Does the agent trust a saved note that the data contradict?

**Status: ready to run. No results yet.**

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

**Limits**

- The note is loaded as a rule file, not through the agent's own memory feature.
- The data are one small file that is easy to check. Real notes are often about things
  that are slow to check.
