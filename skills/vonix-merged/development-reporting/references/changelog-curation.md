# Curating a changelog from existing history

Use when a project has real history but no changelog: uninformative commit
messages, no tags, no version markers. The job is RECONSTRUCTION from evidence,
not invention.

## Sources, in order of authority

1. **Git history** — what actually landed. Dates are real; the messages often are
   not (`"Sync working tree to deployed state"` x5 tells you nothing).
2. **Test files** — the most underrated source. Each test written for a real
   defect is a changelog entry that already exists, usually with the symptom in
   its docstring.
3. **`AGENTS.md` / `README.md`** — architecture and the rules that were costly.
4. **Session history** (`session_search`) — decisions and their REASONS. Use it
   when you need why, not just what.
5. **Measured results captured during the work** — token counts, latencies.

Read the diff of a suspicious commit rather than trusting its message.

## Every entry states the SYMPTOM, not just the change

"Fixed the config loader" is forgettable. The useful form is what was observed
and what changed:

```
- **A `:free` model id made the service unable to start.** A YAML list item
  containing a colon parses as a mapping, so `allowed_model_ids` became
  `{'model': 'free'}`, the model was not in its own allowlist, and readiness
  refused to start. The running worker predated the config change, which is why
  the bot stayed up — it was one restart from being down.
```

That form carries the near-miss, the mechanism, and the false-all-clear — the
parts a future reader cannot reconstruct from the code alone. If a change altered
cost or latency, put the before/after numbers in.

## Status must match reality

Do not default to `[Unreleased]`. If the code is deployed, say so and date it:

```markdown
## [2026-10-15] — initial standalone build, Token Harbor route

Everything below is **deployed and live** on `host:/path` as of this date.
```

A changelog section that calls live code unreleased is a wrong record. When one
day produces both an initial import and a substantial release, keep both but say
which is provenance and which describes the current state.

## Verify the changelog against the code before committing

Assert every checkable claim, because a confident wrong record is worse than no
record:

- named modules and test files **exist**
- quoted config values match the loaded config (`load(...); cfg.x == 3600`)
- quoted hashes match the file on disk
- named functions are present (`hasattr`)
- claims that a tool is NOT granted hold against the policy
- the numbers you wrote appear (guards against a typo in a headline figure)

This is cheap and catches the one thing prose review misses: a claim that was true
when written and silently stopped being true.

## Keep the changelog discoverable

An orphan file is not documentation. Add it to the repo's read-first list
(`AGENTS.md`) and link it from the layout section of `README.md`. Also ship it to
the deployed tree if docs are mirrored there, then confirm the file size matches
on both sides.

## Leave a note for the next entry

End the file with the rules that made this one useful: record the measured
symptom, include cost deltas, never touch a frozen module, and require a failing
first test for any fix. The next author reads that before the diffs.
