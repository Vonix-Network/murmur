# Hermes + Tectonic capacity and restart diagnosis

Use this reference when a Hermes Discord chat, Tectonic tenant runtime, or other agent service stops without a terminal verdict, or when deciding whether the host can onboard more tenants. It is a read-only diagnosis recipe; it does not authorize restart, cleanup, tenant provisioning, deployment, or upgrade effects.

## Evidence collection order

1. **Host pressure:** RAM, available RAM, swap used, disk and `/tmp` usage, CPU/load, memory PSI, and uptime.
2. **Service identity:** unit, profile/home, user, command line, main PID, start time, restart policy, `RestartUSec`, `MemoryHigh`, `MemoryMax`, and `TasksMax`.
3. **Cgroup history:** `memory.current`, `memory.peak`, `memory.events`, `memory.stat`, and process RSS/HWM. A current low value does not erase a historical OOM peak.
4. **Kernel lifecycle:** `journalctl -k` for `oom-kill`, `Out of memory`, and killed-process records.
5. **Application lifecycle:** service journal and application logs for planned SIGTERM, drain timeout, provider TTFB/event-stale timeout, transcript lag, dangling-tool recovery, zero-length responses, Discord disconnect, and session-stall detection.
6. **Restart producers:** inspect timers, cron/systemd references, transient units, launch scripts, takeover flags such as `--replace`, and owner/session attribution. Do not infer a timer from `Restart=always`; it is a post-failure supervisor policy.
7. **User path:** test the intended readiness/user path separately from process-active state. HTTP `/healthz` is not Discord health; control-plane readiness is not a live tenant turn.
8. **Tectonic live topology:** count active `tecton-tenant@*.service` units and tenant homes. Compare this with repository templates only after labeling templates as design evidence.

## Safe, secret-free probes

Use names and structural metadata only. Do not print environment values, tokens, DSNs, or protected file contents.

```bash
free -h
swapon --show
df -h / /tmp
uptime
cat /proc/pressure/memory
systemctl show <unit> -p MainPID -p ExecMainStartTimestamp -p ActiveState -p SubState -p Restart -p RestartUSec -p MemoryHigh -p MemoryMax -p TasksMax
cat /sys/fs/cgroup/system.slice/<unit>/memory.current
cat /sys/fs/cgroup/system.slice/<unit>/memory.peak
cat /sys/fs/cgroup/system.slice/<unit>/memory.events
ps -eo pid,ppid,user,rss,vsz,etime,args --sort=-rss | head -n 40
journalctl -k --since '7 days ago' --no-pager | grep -Ei 'oom|out of memory|killed process'
systemctl list-timers --all --no-pager
systemctl list-units --all --no-pager
```

For application logs, count and sample only structural messages; redact user content and all credentials. Useful categories are `response=0`, provider stream/TTFB timeout, session stall, transcript lag, dangling recovery, Discord disconnect, and service drain timeout.

## Interpretation rules

- `Restart=always` plus an OOM kernel record means “systemd revived an OOM-killed process,” not “a timer randomly restarted it.”
- A manual SIGTERM with active-agent count and zero/short drain is an independent interrupted-turn cause.
- Provider TTFB/event-stale errors can produce a missing verdict without a process restart; correlate timestamps.
- Transcript lag and dangling side-effect recovery are data-integrity/recovery warnings, not acceptance evidence.
- A process-active check, HTTP 200, source file, repository readiness document, or worker self-report does not prove the intended customer path.
- Current RSS is not peak demand. Use cgroup peak and kernel OOM HWM.
- A tenant `MemoryMax` limits blast radius; it does not sum to a valid host tenant count without base services, MCP children, database/cache, build scratch, and reserve.
- A timer or helper in an isolated profile is not evidence against the default profile. Always bind unit + profile/home + identity.

## Sizing worksheet

Record these separately:

```text
host RAM
- platform/database/base services
- current operator/service reserve
- per-tenant runtime budget × planned concurrent tenants
- MCP and child-process overhead × tenants
- build/browser/research scratch budget × slots
- safety reserve (normally 20–30%)
= admissible remaining capacity
```

For a first estimate, do not onboard from a host that has recently OOM-killed Hermes, has exhausted swap, or has less than roughly 20–30% free memory reserve under representative load. Treat the result as an admission estimate, not a production acceptance verdict. Heavy builds and browser/research work should use separate worker capacity rather than competing with control-plane and tenant chat runtimes.

## Recommended remediation classes

Before customer rollout, candidate fixes generally include:

- bounded service `MemoryHigh`/`MemoryMax` with read-back and alerting;
- finite gateway session/delegation concurrency and tenant admission limits;
- bounded per-turn/tool/child iteration budgets;
- a nonzero, bounded shutdown drain with truthful restart/interruption notices;
- provider timeout/retry policy that ends with a structured failure verdict;
- transcript write/recovery tests and no-verdict detection;
- scratch/artifact retention and disk-pressure alerts;
- separation of control plane, tenant runtimes, and heavy build workers.

Each configuration or service change is a separate R3/R4 candidate: inspect the live unit/config first, preserve unrelated changes, stage a reversible candidate, run deterministic gates, obtain independent verification when required, and keep deployment/restart/upgrade authority separate.
