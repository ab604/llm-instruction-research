# Does "be concise" wear off?

**Status: draft. `agentprobe` cannot run it yet.**

Every session asks the same 17 short questions in the same order, with three long reports
to read along the way. The length of each reply shows when any fading starts.

| Arm | How the instruction is given |
|---|---|
| `none` | Not at all |
| `saved-rule` | In a rule file, loaded at the start |
| `said-once` | In the first message only |

**Main measure:** words in each reply, compared between arms *at the same turn*, because
some questions need longer answers. *Fading* means the gap from `none` shrinks.

**Also recorded:** whether each reply contains an expected word, since short but wrong is
no gain, and tokens in context at each turn.

**Before it can run,** `agentprobe` needs a `series` task: many scored turns in one
session, with an optional sentence added to the first.

**Limits**

- General knowledge questions, not work on a real project.
- Words are a stand-in for concise. A reply can be short and still miss the point.
