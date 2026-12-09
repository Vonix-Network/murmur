# Self-driving build loops

A loop that reads a work ledger, dispatches a worker per item, and records status is the
highest-risk job shape: it *reports progress*, so a loop that does nothing looks identical to
one that is working.

## The three defects that make a loop spin without working

All three present as normal operation. Check for them before trusting any run.

### 1. A no-op gate flips items to DONE

A gate of `true`, or an empty command, passes unconditionally. An item whose brief was never
written therefore gets marked complete, and the ledger's DONE count rises while nothing
happened.

```bash
if [ -z "$GATE" ] || [ "$GATE" = "true" ] || [ "$GATE" = "None" ]; then
  say "REFUSED $ITEM: no real gate command"
  exit 2
fi
```

A gate must be a command that inspects the artifact and can fail. "The file exists AND every
required identifier appears in it" is a gate; "the build ran" is not.

### 2. A double-prefixed path silently skips the worker

Storing an absolute brief path and then testing `"$ROOT/$BRIEF"` never matches. The dispatch
branch is skipped, the gate still runs, and the item fails for a reason unrelated to the
code — while the log says "no brief, running gate only".

Keep the brief as a **relative** path in the ledger, join `$ROOT` exactly once at the call
site, and pass the resolved path to both the existence test and the worker.

### 3. Running a gate with no brief produces a meaningless failure

No brief means no work happened. A failing gate then records `GATE_FAILED`, which reads as a
candidate defect and sends the next reader hunting through irrelevant code. Refuse before
the gate:

```bash
else
  say "REFUSED $ITEM: brief missing or unreadable ($BRIEF_REL)"
  exit 3
fi
```

## Ledger shape

One JSON file, one item per unit of work, each carrying what the loop needs to act and what
the next reader needs to audit:

```json
{
  "id": "voice-shell",
  "status": "PENDING",
  "depends_on": ["worker-lane"],
  "brief": "VOICE-SHELL-BRIEF.md",
  "gate_cmd": "test -f shell/index.html && for id in a b c; do grep -q \"$id\" shell/index.html || exit 1; done",
  "gate_exit": 0,
  "gate_log": "loop-logs/voice-shell-gate.log",
  "verified_by": "autonomous loop gate"
}
```

Rules that keep it honest:

- **Relative `brief`, absolute-or-relative `gate_cmd`.** Keep paths joinable exactly once.
- **`depends_on` gates selection.** The loop takes the first PENDING item whose dependencies
  are all DONE, so ordering is data rather than code.
- **`verified_by` names the gate, never the worker.** A worker's name here is the bug.
- **A refusal is not a status.** Refused items stay PENDING with a log line; only a gate
  result writes `gate_exit`/`gate_log`.

## Selection and record loop

```bash
# pick the first runnable item
ITEM=$(python3 - "$LOOP" <<'PY'
import json, sys
loop = json.load(open(sys.argv[1]))
items = {i['id']: i for i in loop['items']}
done = {k for k, v in items.items() if v.get('status') == 'DONE'}
for item in loop['items']:
    if item.get('status') != 'PENDING':
        continue
    if all(d in done for d in item.get('depends_on', [])):
        print(item['id']); break
PY
)

# ... dispatch, then run the gate; only its exit writes DONE
( cd "$TREE" && eval "$GATE" ) > "$LOGDIR/$ITEM-gate.log" 2>&1
RC=$?
# rc==0 -> status DONE, else GATE_FAILED; record gate_exit + gate_log either way
```

## Autonomy needs a scheduler, not a turn

A loop driven from inside a conversational turn stops when the turn ends. Nothing runs while
the owner is away, however firmly the work was described as continuous. Only a detached
scheduler survives: a systemd user timer, a cron entry, or a persistent background process.

On a host without `crontab`:

```bash
mkdir -p ~/.config/systemd/user
cat > ~/.config/systemd/user/<name>.service <<'EOF'
[Unit]
Description=<what it does>
[Service]
Type=oneshot
ExecStart=/bin/bash /absolute/loop.sh
StandardOutput=append:/absolute/logs/systemd.log
StandardError=append:/absolute/logs/systemd.log
EOF
cat > ~/.config/systemd/user/<name>.timer <<'EOF'
[Unit]
Description=Run every 15 minutes
[Timer]
OnBootSec=2min
OnUnitActiveSec=15min
Unit=<name>.service
[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now <name>.timer
systemctl --user list-timers <name>.timer --no-pager
```

Tell the owner which mechanism is in place. "It runs every 15 minutes whether or not this
conversation is alive" is a different claim from "I will keep working", and only the first
is true.

## Wait on a completion marker, not a fixed sleep

A constant `sleep` returns too early or wastes the interval. Block on a marker the job itself
writes, bounded so the watcher cannot hang:

```bash
for i in $(seq 1 50); do
  grep -qE 'COMPLETED|FAILED|TIMEOUT' "$LOG" && break
  sleep 10
done
```

This returns within one poll interval of real completion instead of an arbitrary delay.

## Long-lived side effects accumulate

Every demo server, watcher, and probe process launched across a session keeps running unless
something stops it. Hours later the host holds a dozen stale listeners, and any status report
that names them as "active" is wrong. Before reporting state, list them and note ages:

```bash
ps -eo pid,etime,rss,args | grep '<process-pattern>' | awk '{print $1,$2,$3}'
ss -ltnp | grep -E ':(port1|port2) '
```

An entry older than the work it belongs to is residue, not activity.
