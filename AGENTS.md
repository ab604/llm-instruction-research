# Working in this repo

This repo is public. Session logs, prompts and personal instructions must never
be committed: keep them in a `private/`, `arms/current/`, `arms/trimmed/` or `runs/` folder, which
git ignores.

- Each question gets its own numbered folder, such as `03-memory-files/`.
- Keep a `notes.md` there as you work: what you tried and what you learned.
- Finish with a `README.md` report: the answer, the evidence, the limits.
- Shared code lives in `src/agentprobe/`, with tests. Only `adapters.py` and
  `docker/` may know about a particular agent.
- `agentprobe run --go` spends money. Get a person's agreement first.
- Never compare arms on one run each. Report the spread between repeats.

## Show the prompts

Following [simonw/research](https://github.com/simonw/research), a reader should be
able to see what was asked for as well as what came out.

- Put the prompts that led to a change, word for word, in its commit message or pull
  request under a `Prompts:` heading. If one holds anything private, replace that part
  with `[removed]`.
- Name the agent and model that did the work.
- Link a transcript only once a person has read all of it and agreed. Transcripts hold
  loaded memory, personal rules and file contents, not only the conversation.

Checks: `uv run ruff format --check . && uv run ruff check . && uv run pytest`
