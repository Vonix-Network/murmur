---
name: session-cache-discipline
description: Manage Hermes memory and prompt-cache efficiency.
license: MIT
author: Hermes
version: 2.0.1
category: hermes
---

<!-- provenance: hermes-oro:hermes/session-cache-discipline sha256:296def7d6f3b063f; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Session-cache-discipline router

Use for long Hermes sessions, prompt/cache growth, compaction, memory/provider changes, gateway continuation, skill-load ordering, or unexplained token/cost changes.

## Contract

- Keep always-loaded identity/safety compact; load only the smallest triggered skill/reference set. Do not duplicate catalogs/procedures in memory/profile.
- Batch independent reads/memory edits, avoid dumping huge logs/tool output, checkpoint durable artifacts, and use new sessions at milestone boundaries when cache/summary cost dominates.
- **Cost is per TURN, not per byte.** Every tool call re-sends the entire prompt. Reading four small records in four calls is four prompt re-sends; the disk read is free. When a task needs N independent artifacts, prefer one call that returns all of them over N calls — see `references/turn-batching-and-boot-context.md` for the measured model and the framed-payload script pattern.
- Never interrogate a state DB with an unqualified `SELECT` or a filter on a status/state column whose value vocabulary you have not enumerated: `GROUP BY` the column first or bound the query with `LIMIT`. A predicate you guessed wrong can match nearly every row and cost hundreds of thousands of characters of context in one call.
- Distinguish resident catalog, loaded skill payload, model input/cache read/write, tool output, and compression. Static byte reduction is a proxy, not billed-token proof.
- For drops/loops, attribute the initiating ingress and correlate session/gateway/provider timestamps before changing routing. A completed cron/history or friendly UI bubble is not a trigger.
- Config/state belongs in live config/profile files, not durable memory. Never expose credentials or private transcripts.
- Durable memory entries MUST be compact declarative facts or preferences with an explicit subject; procedures belong in skills and current task state belongs in the session.

## Route

- Provider/cache diagnostics: `references/hermes-provider-cache-diagnostics.md`.
- Turn batching, per-turn prompt re-send cost, and single-call multi-record loading: `references/turn-batching-and-boot-context.md`.
- Memory ownership, capacity, declarative wording, and MEMORY/USER/SOUL separation: `references/memory-management-and-wording.md`.
- Gateway auto-resume/continuation: `references/gateway-auto-resume-triage.md`, `references/hermes-durable-continuation-watchdogs.md`.
- External memory benchmarking: relevant `references/*memory-provider*`.
- Skill optimization: `skill-library-curation`.

Verify with fresh `hermes prompt-size`, session/gateway state, and provider usage records where available.
