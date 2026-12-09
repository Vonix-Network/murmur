<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Mass delegation: N lanes on TWO providers in one wave pair

When the owner asks for many concurrent workers split across two providers ("5 on G0I,
10+ on deploy"), the mechanism is `delegate_task` — **not** backgrounded CLI processes.
Native children live inside the parent's process tree, so they survive turn boundaries
and avoid the `bash -lic` wrapper trap where the PID you were handed exits early while
the real worker runs on unwatched.

### The route is global; per-task pins do not exist

`delegation.backend: default` **ignores `delegate_task(model=…, provider=…)`.**
`route_task()` returns the config block verbatim — its docstring says it "adds no schema
parameters" — so a per-task pin is accepted and discarded, and every child runs
`delegation.model` on `delegation.provider`.

Verify before designing a multi-provider fan-out:

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py
sed -n '/^delegation:/,/^[a-z]/p' ~/.hermes/profiles/<p>/config.yaml
```

### Two-wave dispatch: set, dispatch, set, dispatch

```bash
# Wave 1 — provider A
hermes config set delegation.provider g0i_openai
hermes config set delegation.model deepseek-v4.1-flash
delegate_task(tasks=[lane1 … lane5])          # dispatch in the same turn

# Wave 2 — provider B
hermes config set delegation.provider deploy_openai
hermes config set delegation.model deepseek-ai/deepseek-v4.1-flash-1017
delegate_task(tasks=[lane6 … lane16])         # dispatch in the same turn
```

**Already-dispatched children keep the route they launched with.** Moving the config
between waves does not migrate, disturb, or retarget a running child — so a correction
to a live lane needs `steer`, never a config change.

### Probe each provider with the EXACT model id, before its wave

A provider key is not a model id. The same family is spelled differently per gateway:
`deepseek-v4.1-flash` on `g0i_openai` vs `deepseek-ai/deepseek-v4.1-flash-1017` on
`deploy_openai`. The wrong spelling returns `HTTP 400: Invalid Model Name` and the
worker dies in seconds.

```bash
python3 - <<'PY'
import re,json,urllib.request
cfg=open('/home/vibegonex/.hermes/profiles/oro/config.yaml').read()
m=re.search(r'<provider>:\s*\n\s*api:\s*(\S+)\s*\n\s*api_key:\s*(\S+)', cfg)
base,key=m.group(1),m.group(2).strip('"\'')
req=urllib.request.Request(base.rstrip('/')+'/models', headers={'Authorization':'Bearer '+key})
print([x['id'] for x in json.load(urllib.request.urlopen(req,timeout=25))['data']][:20])
PY
```

Then a single-task probe that must **execute a tool**, not just answer:

```python
delegate_task(tasks=[{
  'goal': 'Run `git -C <repo> rev-parse --short HEAD` and report the hash and your model name.',
  'context': 'Two actions only. Do not explore. Do not build.'}])
```

Read the transcript for a real `tool` line with a result plus `exit_reason=completed`. A
probe answered from memory proves nothing.

### Disjoint PATHS, one shared tree

A shared tree works when ownership is stated as *paths*, not directories. Every brief
must carry:

- **write only these paths; everything else is read-only to you even if it looks wrong**
- commit by explicit path — **never `git add -A`** (other lanes' in-flight edits share
  the index)
- never `git checkout` / `reset` / `stash` / `revert` / `rebase`
- a dirty `git status` full of foreign files is **normal**; never clean it
- if a fix needs a file you do not own, report `NEEDS_CROSS_LANE: <path> — <why>` and
  stop that item; the parent sequences it

### Cap the host, not the lane count — and forbid lane builds

Lanes are API-bound, so 16 lanes on 4 cores is fine. **Builds are the exception and they
are fatal.** Five lanes each running `./gradlew --no-daemon` forked 4 GB JVMs apiece,
demanded 20 GB on a 15 GB host, drove load to 9.4 on 4 cores, and every lane died with
an empty log after 12 minutes and zero commits.

So: **workers write code and commit; the parent compiles and tests.** State it as a
prohibition and **delete every build command from each lane's own "verify" section** —
leaving even one in place is how the rule gets violated. Add a shared-daemon
`~/.gradle/gradle.properties` with a bounded heap as a second line of defence.

### Size each lane to ONE deliverable, or nothing gets delivered

A 15 KB partition document handing each lane five to seven defects produces **all
discovery and no delivery**: sixteen lanes reached 21–74 tool calls each after ten
minutes with **zero files written and zero commits**. Every lane was still reading its
own brief when the useful work should have started.

The fixed costs compound — a lane re-reads the partition, locates its files, and
re-derives context for each defect it owns. Five defects per lane means five
rediscoveries. Split finer instead:

- **One defect (or one tightly-coupled pair) per lane.** Sixteen lanes × 1 defect lands
  code; sixteen lanes × 6 defects lands nothing.
- **Put the shared rules inline in each task, not only in a document.** The document can
  carry the file partition; the task body carries "do not build", "commit by explicit
  path", "write only these paths". A worker that must open a document to learn its
  constraints spends budget before its first useful action.
- **Demand a first-edit milestone**: "your first write must land within N tool calls;
  if you have not written by then, you are over-reading — stop and write the smallest
  correct change." Without this, reading expands to fill any budget.
- **Verify delivery with writes, not calls.** `grep -c 'tool  *| -> \(write_file\|patch\)'`
  across the live transcripts; a fan-out at 650 tool calls and 5 writes is failing even
  though every process is alive and every transcript is large.

### Map slot ids to lane ids before you need to steer

`delegate_task` returns subagent ids (`sa-6`, …) that **do not map to your lane numbers
in dispatch order** — the slot order is an artefact of the batch, not of your partition.
Steering "lane 5" by guessing its id redirects the wrong worker.

Recover the mapping from the transcripts, which contain the assignment text:

```bash
for d in deleg_*; do
  for T in ~/.hermes/profiles/<p>/cache/delegation/live/$d/task-*.log; do
    slot=$(basename "$T" .log | sed 's/task-//')
    lane=$(grep -o 'You are LANE [0-9]*' "$T" | head -1 | grep -o '[0-9]*$')
    [ -n "$lane" ] && printf 'slot%-3s lane%-3s %s\n' "$slot" "$lane" "$d"
  done
done | sort -k2 -n
```

This works only because every task text names its own lane — **put the lane identity in
the task goal or context verbatim** ("You are LANE 7") so the mapping is greppable
later. Do this once at dispatch, write the map down, and use it for every steer.

### A child that is still researching after N minutes has already failed

Small bounded tasks ("fix this one failing test") are the most seductive to delegate and
the worst candidates for it. Observed: two rounds of three children, all given a *single
named failing test* with its file path, still produced **zero writes after 25 minutes** —
every transcript large, every child alive, all of them reading adjacent source, grepping
for records, and fetching documentation for a build-system question nobody had asked.

Read the transcripts rather than the liveness. The signal is writes, not calls:

```bash
for T in ~/.hermes/profiles/<p>/cache/delegation/live/<deleg>/task-*.log; do
  printf '%-10s %6sB writes=%s\n' "$(basename "$T" .log)" "$(stat -c%s "$T")" \
    "$(grep -cE 'tool *[|] -> (write_file|patch)' "$T")"
done
```

Rules that follow:

- **A one-test fix belongs in the parent.** The discovery cost that makes a lane pay off
  is *parallel* discovery; a single named test has none. Delegate it and you pay a worker's
  whole context-building pass to do an edit you could have made while writing the brief.
- **Put the diagnosis in the brief when you already have it.** If your own investigation
  identified the mechanism ("the fixture sits exactly on an exclusive cutoff, move it to
  `T0+2`"), state it as an instruction with the file path. A child re-deriving a mechanism
  you have already proven is the expensive failure mode.
- **Steer with the answer, not with encouragement.** "Work faster" does nothing; "use this
  mechanism and finish in one edit, edit only this file, then stop" is delivered and
  actionable. Do it at the first sign of over-reading, not after the round ends.
- **Stop the round the moment you decide to do it yourself.** Interrupting returns partial
  results as messages later; do not wait for them. Continuing to poll children you have
  already mentally replaced is the most expensive form of waiting.
- **A model/provider flip mid-round does not fix architecture.** Re-probing a provider and
  re-dispatching the same over-scoped brief reproduces the same zero-write outcome.

Corollary to "size each lane to ONE deliverable": one deliverable is still too much when
*the parent already knows how to do it*. The divide is not only by size but by **who holds
the context** — a lane needs to bring discovery you cannot do yourself, or your parallelism
is buying overhead.

A fan-out is not progressing because N processes exist. Gate on
`git rev-list --count <base>..HEAD` rising and per-lane report files appearing. A lane
whose log is 0 bytes under `-Q` is normal — stdout is suppressed until exit; judge it
from the live transcript or the session record.
