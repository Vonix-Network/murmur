# Managing requirement churn during a long autonomous build

During a multi-wave build the user often sends a STREAM of mid-flight messages:
new features, corrections, "security notices," naming tweaks, "that's
additional," and finally "I'm going to sleep now / continue." The build succeeds
or fails on how disciplined you are about CAPTURING these without dropping any,
without derailing in-flight work, and without over-reacting. Patterns below are
from the Tectonic Agents SaaS session (2026-07-13), where ~15 interleaved
requirement messages arrived across one long build.

## 1. The todo list is the durable backlog — write EVERY incoming ask to it immediately

The moment a new requirement/correction arrives, add it to the `todo` list
before doing anything else with it. The todo list survives context compaction
(it's re-injected), so it is the one structure that guarantees nothing is lost
across a long session. Memory is for durable cross-session facts; the todo is
for "the set of things the user has asked for this session that aren't done
yet." When the user later says "get everything remaining done in backlog," the
todo list IS that backlog — if you didn't capture an ask there, it's gone.

Real payoff: after the user went to sleep, "finish all backlogged stuff" was
executable precisely because every interleaved ask (per-agent models, custom
providers, PAYG copy, SSH/SFTP, KB reframe, industry-grade directive, dir-jail,
marketing sync, username correction) was already a todo item with enough detail
to dispatch from.

## 2. Classify each incoming message before acting: instruction vs. notice vs. correction vs. scope-tag

Not every message is a "do this now" order. Mis-classifying causes either
derailment (dropping good in-flight work to chase a note) or dropped work
(treating an instruction as a mere FYI). The four shapes seen this session:

- **New feature / real instruction** ("we need per-agent model selection",
  "SSH key setup where agents get SFTP control") → add to backlog, build when
  its turn comes. Don't necessarily interrupt the current wave.
- **Security NOTICE, not a drop-everything order.** The user said "Basically
  just a security notice" AFTER flagging that Hermes isn't directory-locked.
  That phrasing means "log this as a high-priority concern," not "abort the
  current task this instant." Capture it as a P0 backlog item; you don't have
  to nuke in-flight work to acknowledge a notice. (But when they then say "You
  are to fix that issue" — THAT is the escalation to act.)
- **Correction to a prior ask** — patch the existing backlog item in place,
  don't add a duplicate. See §3.
- **Scope tag** — a terse "that's additional" / "this is additional" after a
  message means "this is a NEW backlog item, not part of what you were just
  doing." Treat it as a delimiter: the preceding message is its own line item,
  not a rider on the current task.

## 3. Serial corrections to the same value: only the LAST one counts — confirm it back

When the user corrects the same thing multiple times in quick succession, apply
ONLY the final value and echo it back so there's no ambiguity. Real sequence
this session for the per-tenant OS username prefix:

```
"tectonix_username or something"   →  "tectonic_"  →  "no no tectonic_"
```

The naming churned `tecton-%i` (original) → `tectonix_` → `tectonic_`. The trap
is applying an intermediate value or, worse, half-applying two of them across
different files. Discipline: (a) treat the newest message as authoritative and
overwrite any earlier value in the backlog item, (b) explicitly confirm the
final value in your reply ("corrected: the prefix is `tectonic_`"), (c) if the
value is a durable convention, save it to memory once it's settled — but NOT
mid-churn, or you'll persist an intermediate wrong value. Wait for the last
correction before the memory write.

## 4. "I'm going to sleep now / continue" = full autonomous authorization

When the user hands off ("going to sleep", "continue", "finish all backlogged
stuff with that as top priority") they are authorizing you to run the entire
remaining backlog unattended. At that point:

- Re-read the todo backlog; that's your work queue.
- Honor any priority tag they attached ("with that as top priority" → the
  security dir-jail item leads).
- Dispatch the disjoint remainder as one big fan-out wave (per this user's
  one-big-wave default), keep interconnected shared-type work on the main
  thread, verify live, commit+push each piece, then run the review loop.
- Leave a concise pass/fail + files + blockers report for when they wake.

Do NOT ask a clarifying question you could answer yourself once they've said
"continue" and gone offline — a clarify sent to an asleep user just stalls the
whole backlog. Pick the sensible default, note the assumption, proceed.

## 5. Fold a mid-flight correction into an already-dispatched subagent's scope

When a correction (e.g. the `tectonic_` username) arrives AFTER you've already
dispatched the subagent whose work it affects, you can't edit the in-flight
task. Options, in order: (a) if the correction is small and mechanical, note it
in the backlog item and apply it yourself on the MAIN THREAD when you ingest and
wire the subagent's output — this is usually cleanest; (b) if it's large, let
the current subagent finish, then dispatch a follow-up that does the correction
against the landed code. Either way, record it on the affected todo item
immediately so the ingest step doesn't forget to apply it. Real case: the
`tecton-%i` → `tectonic_<tenant>` rename landed as a "FOLD IN on ingest" note on
the in-flight dir-jail security item.

## 5b. Ask exactly once per decision — never re-ask a question the user already answered

This user wants to be asked about genuine design decisions rather than have you guess ("I would rather you build the perfect mod by asking more"). But asking is only valuable while it is *new* information. Re-asking an answered question burns the user's patience faster than not asking at all, because it signals you did not read their answer.

Rules:

1. **Re-read the response log before every clarify call.** If the answer is already in this session, use it — do not put it back to the user.
2. **Batch independent questions into one call.** The user may not answer all of them at once (partial/`timed_out` responses are normal), so plan for a follow-up on only the unanswered entries.
3. **When a question times out, do not re-send it verbatim.** Answer it yourself from the strongest available evidence (the code, the earlier answers, the safest default) and state the assumption. Only escalate if the choice genuinely changes the artifact and no default is defensible.
4. **Never repeat a question whose answer contradicts another answer** — that is a signal to reconcile the conflict explicitly in prose ("you said X here and Y there; which wins?"), which is a *new* question and legitimately worth asking once. Ask it as one conflict-resolution question, not as a fresh round of the same choices.
5. **A repeated clarify reads as a loop.** If you catch yourself asking the same thing a second time, the correct move is to state your interpretation of the settled design in a compact numbered list and ask only "correct me if I misread" — that is one message, it is cheap to answer, and it advances the build.

If the user responds with visible friction ("I have answered already", "is this all?"), stop questioning immediately, restate the settled model in one line each, and proceed to build. Do not apologise at length and do not ask a further confirmation question to repair the previous one.

## 5c. Ask with self-contained options the user can actually see

Render each option as a real selectable row (the structured choices mechanism), not as prose inside the question text. A question whose options are only described in the body is unanswerable through the picker, and the user will ask you to re-send it — costing a full round trip. Keep option labels short enough to read in a chat client, put the recommended option first, and include the concrete consequence of each choice rather than an abstract label ("sellers are paid instantly; no money is ever queued" beats "Option A").

## 6. Memory-consolidation-fails-under-churn: don't loop, defer the write

Saving a new durable fact mid-churn can fail repeatedly if the memory store is
near its char cap (the batch keeps overflowing even after trims). Do NOT retry
the same memory write 4+ times — after ~2 failed consolidation attempts, stop,
leave memory unchanged, and rely on the todo item (which persists across
compaction) to carry the fact until a later turn when you can trim properly. The
work is not blocked by the memory write; the backlog item is the safety net.
Chasing a full-memory write mid-build burns turns for no progress.
