# Measurement recipes

Concrete probes for attributing latency and memory before proposing an optimization.
Every recipe here produced a decision that contradicted the initial guess.

## 1. Turn-log latency split (model vs tools)

An LLM service's wall clock is model rounds plus tool calls. Compute both from the turn
log rather than guessing. Adapt field names to the log's schema.

```python
import json, collections

tool_ms = model_ms = 0
rounds_hist = collections.Counter()
for line in open("/var/log/<svc>/turns.jsonl"):
    try:
        d = json.loads(line)
    except Exception:
        continue
    if d.get("source") != "<the-public-surface>":   # exclude admin/probe traffic
        continue
    elapsed = (d.get("elapsed_s") or 0) * 1000
    tools = d.get("tool_ms_total") or 0
    tool_ms += tools
    model_ms += max(0, elapsed - tools)
    rounds_hist[d.get("rounds") or 0] += 1

total = max(tool_ms + model_ms, 1)
print("tool  %.1f%%" % (100 * tool_ms / total))
print("model %.1f%%" % (100 * model_ms / total))
for r in sorted(rounds_hist):
    print("rounds=%-2s %5d turns" % (r, rounds_hist[r]))
```

**Read the rounds histogram, not just the mean.** A bimodal distribution where most turns
take exactly one round and a minority take 6–12 tells you the fix is *reducing rounds*, not
shaving microseconds. One extra round is a full transcript re-send: seconds and thousands of
tokens. If 58% of turns are `rounds=1` and 17% are `rounds>=6`, the tail is the cost, and
any change that removes a round from every answer dominates every other optimization.

Also compute percentiles, never just the mean:

```python
el = sorted(r["elapsed_s"] for r in rows)
n = len(el)
print("p50=%.2fs p90=%.2fs max=%.2fs" % (el[n//2], el[int(n*0.9)], el[-1]))
```

A p50 of 3.8 s with a p90 of 35 s means the service is fine for most players and terrible
for a sixth of them — which is a different bug than "it is slow".

## 2. Per-integration p90 from an audit table

If the integration layer writes an audit row per call, percentile directly instead of
inferring from the turn log:

```sql
select tool_name,
       count(*) as n,
       round(percentile_cont(0.5) within group (order by latency_ms)) as p50,
       round(percentile_cont(0.9) within group (order by latency_ms)) as p90,
       max(latency_ms) as max_ms
  from <audit_table>
 where ts > now() - interval '7 days' and latency_ms is not null
 group by 1 having count(*) >= 3
 order by p90 desc nulls last
 limit 20;
```

The `having count(*) >= 3` filter keeps one-off calls from topping the list. Read the shape:
a tool at 8.4 s p90 that shells out to a remote API cannot be fixed by changing languages; a
tool at 65 ms p90 that is in-process is already done. This table is what tells the difference
between "our code is slow" and "someone else's server is slow".

## 3. Isolation-test RSS attribution

To find what a process's memory is actually spent on, run the same binary with the suspect
component pointed at nothing and diff resident memory. Do not infer from source size.

```bash
# baseline
p=$(systemctl show <unit> -p MainPID --value)
ps -o rss= -p "$p" | awk '{printf "with component:    %.1f MB\n", $1/1024}'

# same binary, component disabled, in a throwaway unit
systemd-run --unit=<svc>-probe --uid=<svc> \
  --property=EnvironmentFile=/etc/<svc>.env \
  --property=Environment=<COMPONENT_PATH>=/nonexistent-<x> \
  --property=Environment=<LISTEN_ADDR>=127.0.0.1:3191 \
  <binary> <subcommand> --config <config>

sleep 6
p=$(systemctl show <svc>-probe -p MainPID --value)
ps -o rss= -p "$p" | awk '{printf "without component: %.1f MB\n", $1/1024}'

systemctl stop <svc>-probe; systemctl reset-failed <svc>-probe
```

Use a spare port so the probe never collides with the live listener. Always `reset-failed`
the probe unit or it lingers in a failed state. Express the result as a share of the process:
"24.9 MB of 37.1 MB — 67%" is a number that decides whether to engineer; "the corpus is
large" is not.

## 4. Duplication count

Before optimizing a computation, count how many processes perform it:

```bash
ps -eo pid,rss,args | grep <binary> | grep -v grep
for u in <unit-a> <unit-b>; do
  p=$(systemctl show "$u" -p MainPID --value)
  printf '%-14s %s\n' "$u" "$(ps -o rss= -p "$p" | awk '{printf "%.1fMB", $1/1024}')"
done
```

Two units of the same binary both reporting the same corpus page count at boot means the
same work is done twice. The saving from merging is the full duplicate copy — usually more
than any single-copy optimization can achieve, for a fraction of the complexity.

### Measuring the result honestly: PSS, not summed RSS

Summed RSS overstates the saving if any pages are shared, and RSS alone misleads once a
mapping is involved. Read proportional set size, which charges each physical page once:

```bash
p=$(systemctl show <unit> -p MainPID --value)
grep -E '^Pss:' /proc/$p/smaps_rollup | awk '{printf "PSS %.1f MB (unique pages)\n", $2/1024}'
ps -o rss= -p "$p" | awk '{printf "RSS %.1f MB\n", $1/1024}'
```

Quote PSS as the real figure when available and always say which one you are quoting —
"RSS 75.4 → 38.4 MB, PSS ~70 → 35.5 MB" is a claim the owner can check. A single process
holding the only copy of an index shows RSS ≈ PSS, which is itself the evidence that the
duplicate is gone.

## 5. First-request-after-restart latency

The probe that catches the lazy-loading regression. Boot RSS alone will look like a win.

```bash
systemctl restart <unit>
sleep 2
# time the FIRST request and the second, in the same run
```

```python
for label, q in [("first (cold)", q1), ("second (warm)", q2)]:
    t0 = time.time()
    reply = ask(q)
    print("%s [%.2fs]" % (label, time.time() - t0))
```

Compare against the same measurement taken before the change. A drop from 21 s to 4 s is
still a 4 s stall on the first question after every restart; the fix is to warm on a
background thread at boot and re-measure until first-request latency matches warm latency.

## 6. Is the resource actually scarce?

Before saving memory, check the host has a shortage:

```bash
free -m                       # used / available
vmstat 1 3                    # swap in/out activity
systemctl show <unit> -p CPUUsageNSec --value   # cumulative CPU since start
ps -o pid,pcpu,rss,comm -p <pids>               # instantaneous CPU%
```

Watch three traps:

- **Summing Postgres RSS double-counts `shared_buffers`.** Many backends each report the
  shared segment as resident, so 134 processes summing to 1.4 GB may be ~600 MB unique. Note
  `shared_buffers` and say the sum is inflated.
- **CPUUsageNSec is cumulative, not a rate.** 1.11 s since boot on a service up for days is
  idle. Do not report a process count as a CPU cost on an idle box.
- **A full swap with free RAM available** is a real symptom (a past memory spike, or a
  `swappiness` mismatch) but it is not the optimization target you were asked about. Report it
  separately as an observation.
