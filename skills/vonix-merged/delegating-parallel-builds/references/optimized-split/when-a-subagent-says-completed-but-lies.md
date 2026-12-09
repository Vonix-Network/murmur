# When a subagent says "completed" but lies

_Source: `software-development/delegating-parallel-builds/SKILL.md` split from staged optimization 20260702T230816Z._

Subagent self-reports are not verification. A subagent claiming "all 25 endpoints working, smoke tests pass" tells you what it INTENDED, not what's actually on disk. Always:

1. `ls` / `stat` the files it claims to have written (size > 0, perms correct)
2. Run a real smoke (curl the endpoint, restart the service, parse the response) on the main thread
3. If the subagent's report doesn't match reality, dispatch a follow-up to fix — don't lecture, just send a corrected goal

## Interrupted batches leave partial trees (VenaryAdminMUI Phase 1, 2026-07-16)

A parallel 3-task fan-out returned `status=interrupted` for **every** child (~106s). That is **not** "zero progress":

- Some owned files were full implementations (hundreds of lines).
- Sibling stubs were still `export default function X() { return null; }`.
- Parent re-dispatch of the whole wave would thrash finished work and risk clobbers.

**Recovery sequence (parent thread):**

1. `wc -l` / `head` every owned path from the batch — classify **complete / partial / stub**.
2. Keep complete files; fix only compile errors (e.g. missing icon export names).
3. Finish stubs/partials **inline** (or one combined single-task agent if still huge).
4. Parent runs `tsc -b` + real build + mock/live QA — never trust "interrupted" as total failure and never treat "completed" without disk proof.

Same class as auth-handshake races: if a second parallel re-dispatch fails, **stop fanning that slice out** and finish it yourself.
