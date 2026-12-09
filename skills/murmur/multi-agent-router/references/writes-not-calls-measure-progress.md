<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Writes, not calls, measure progress

A fan-out at 650 tool calls and 5 writes is failing while every process is alive and every
transcript is large. Gate on writes and commits:

```bash
for T in ~/.hermes/profiles/<p>/cache/delegation/live/<deleg>/task-*.log; do
  printf '%-10s %6sB writes=%s\n' "$(basename "$T" .log)" "$(stat -c%s "$T")" \
    "$(grep -cE 'tool *[|] -> (write_file|patch)' "$T")"
done
```

Low CPU is neither progress nor a stall — a headless worker awaits remote inference at
`0.0 %`. Distinguish states with evidence, not elapsed time:

```bash
ps -o pid,stat,etime,pcpu,args -p <pid>
cat /proc/<child>/wchan            # do_epoll_wait / do_wait = blocked, not computing
ss -tnp | grep "pid=<child>"       # what it is blocked ON
```
