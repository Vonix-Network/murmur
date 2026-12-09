# The "context contract" for subagents

_Source: `software-development/delegating-parallel-builds/SKILL.md` split from staged optimization 20260702T230816Z._

Every subagent dispatch's `context` field MUST include:
- Source-of-truth file paths (where is the project root, where do they edit, where do they NOT touch)
- The user's voice/quality bar ("operator wants industry-grade", "match surrounding style", "no chatGPT-isms")
- Hard rules (no git push, no service restarts, no secrets in transcripts)
- What "done" looks like (write a report to `/tmp/subagent-<name>-report.md` with file list + line counts)

Every dispatch's `goal` field MUST be self-contained — the subagent has NO memory of your conversation. If you don't say it in the goal/context, the subagent doesn't know it.
