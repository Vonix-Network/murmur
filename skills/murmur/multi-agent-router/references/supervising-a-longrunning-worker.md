<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Supervising a long-running worker

**Read the transcript's `end status` before classifying anything.** Every completed lane writes a
`final | end status=…` line, and it is the first diagnostic — a lane whose tail already says
`status=failed` is not running, not stalled, and not progress, whatever the liveness list shows.
Empty rounds that look like "still thinking" are frequently a provider `429`/`404` recorded in
that line, and the useful part of the error (`usage limit … resets in N minutes`, or
`'<model>' is not available right now, try one of: …`) is in the same two or three lines.
Read them before spending another poll on that lane, and report the provider fact rather than
"no progress yet".

**A lane can stop *after* finishing its edits.** A provider failure usually lands on the report,
not on the work, so "status=failed, no commit" routinely means "complete tree, uncommitted".
Check `git status --short` and run the suite before labelling such a lane partial — see the
dead-worker rescue order below, which starts from that check for exactly this reason.

**Do not idle-sleep as a substitute for work.** A foreground `sleep 180` before checking a
job reports nothing, blocks the turn, and hides that you had nothing to do while waiting.
Prefer reading the artifact or log NOW, and bound anything you must wait on
(`timeout <n> <cmd>`, or a tracked background job with a completion notice) so the turn
returns and you can do independent work.

**When the owner names a cadence, that cadence is the contract.** "Keep me up to date, use
sleep 120" means an explicit 120-second wait *then* a report — honor it, and honor it as a
**foreground** bounded wait. A backgrounded sleep returns immediately and proves nothing, so
the loop silently degrades into polling with no interval at all; the owner will notice and
correct you. Two rules that make the loop useful rather than ceremonial:

1. **Wait the named duration in the foreground, then report what changed.** `sleep 120` in a
   foreground call with a generous tool timeout, then a status line naming commits, executable
   counts, and blockers — not a restatement of the same list.
2. **Do real work between checks when there is any.** A cadence the owner asked for is a
   reporting interval, not a licence to stop working; the worst version of this loop is six
   identical "still running" reports while the parent had actionable work available.

Without an owner-named cadence, keep the default poll bound short: **15–30 seconds maximum.**
Two consecutive 25-second checks that show a climbing commit or call count prove liveness;
one four-minute block proves nothing and leaves the owner without a status for the whole
duration.

- Read the artifact or log NOW. If it has not changed, say what it currently is and move
  to independent work; the file's mtime and size are the evidence, not the wait.
- Bound the command so it returns: `timeout <n> <cmd>` or a tracked background job with a
  completion notification. Then do something else and let the notice arrive.

**Diagnose quiet workers through session activity before declaring a hang.** One-shot stdout may contain only the final reply, and a low-CPU parent in `epoll_wait` may be awaiting healthy remote inference or a tool/build child. Read the exact worker session's recent tool events and activity timestamps, inspect child processes/build logs, and compare tracked AND untracked source changes before classifying it as progressing, discovering, blocked or stalled. Use scoped read-only session metadata; do not dump unrelated transcripts or hidden reasoning. Distinguish the states with evidence rather than elapsed time:

```bash
ps -o pid,stat,etime,pcpu,args -p <pid>
cat /proc/<child>/wchan            # do_epoll_wait / do_wait = blocked, not computing
ss -tnp | grep "pid=<child>"      # what it is blocked ON
```

Treat a stall as established only when session events, source artifacts and child/tool activity all stop advancing and transport evidence identifies a failure or exhausted retries. Preserve partial work and use the supported same-session continuation after the prior writer has quiesced; never kill a healthy worker solely for quiet stdout, low parent CPU or socket wait. Recent tool calls prove activity, not implementation: report baseline discovery/builds separately from new source and exercised feature gates.

Recover a confirmed failed lane as part of the current workstream rather than repeatedly listing it in owner status replies. Preserve its actual source and session first, select the supported same-route continuation or owner-authorized successor, and verify the first delivered instruction and source milestone. Do not resume an active gateway-owned session merely because its local CLI exited: queued admissions can survive the client, so establish session-level quiescence or isolate the successor's writable tree and explicitly leave cancellation unconfirmed.

On provider failure, read the actual response body before trusting the wrapper's category: an organization-paused or balance/terms refusal is an account blocker even when labeled malformed input. Stop automatic retries across the affected provider, preserve candidates and evidence, and request restoration or an authorized route change; never infer verified charges from cumulative local token totals.

On completion, inspect final content, artifacts and usage disposition as well as the process exit. An exit code of zero can accompany `empty_response_exhausted`, a generic no-reply warning or incomplete HTML. Validate the promised files and scripts before calling a lane complete. Make completion wrappers preserve the child exit code; a final unconditional marker proves only that the wrapper reached its last line.

**Never `pkill -f <pattern>` when the pattern appears in your own command line** — the
shell running it matches and kills itself (exit `-15`), so the cleanup that followed never
runs and the worker survives. Resolve PIDs first, then kill them by number in a form that
cannot match itself:

```bash
ps -eo pid,args | grep '[B]RIEF-NAME' | awk '{print $1}'   # bracket trick avoids self-match
# then, in a separate call:  kill -9 <pid> [<pid> …]
```

After a kill, confirm by counting the survivors rather than assuming success, and inspect
whether the worker wrote anything before it died — a hung worker that produced no files is
a clean re-dispatch, while a hung worker mid-write needs its partial artifact preserved.
