# "What do you know" — owner situation sweep

Trigger: the owner asks a bare `what do you know`, `status`, `where are we`, or
similar with no named target. That is a request for a **verified live state sweep
across the whole estate**, not a memory dump and not a project report. Answering it
from `MEMORY.md` or session history is a failed answer: memory says what was true
when it was written, and the owner is asking what is true now.

## Rules that decide the shape

- **Lead with what is verified live, then what is broken, then what you do not have.**
  Do not lead with your own identity/model/config — the owner already knows who he is
talking to.
- **Every line carries its evidence kind.** A port that answered a health check, a
  systemd `active` state, a panel snapshot, and a file's mtime are four different
  strengths of claim. Never blend them into one confident sentence.
- **A single failed probe is not an outage.** `curl` returning `000`, a DNS hiccup, or
  a TLS stall is one observation. Re-probe three times before writing the word
  `down`; if it recovers, the finding is "transient, recovered" and gets one clause,
  not a section. Reporting a healthy service as down costs more trust than missing a
  real outage.
- **Probe the health path, not the root.** A `404` on `/` with `200` on `/health` is a
  normal app shape (API routers, SPA hosts, admin upstreams). Never report a service
  as broken from a root-path status code alone.
- **`running` is not healthy and `unknown` is not stopped.** See
  `pterodactyl-game-server-ops` for the panel-state rules.
- **Absent control-plane records are a first-class finding, not a skipped step.** If
  the constitution's coordination registry, manager roster, acceptance ledger, or
  operator handoff paths do not exist, say so explicitly with the paths you checked
  and the hosts you checked them on, then reconstruct state from live reads. Silently
  omitting the reopen step, or worse, narrating what those records "say" from memory,
  is fabrication.
- **Empty is a finding.** Zero kanban tasks and zero `projects.db` rows mean the
  control plane is idle, not that the sweep is incomplete. Report the emptiness.

## Procedure

Batch independent reads in one turn — this sweep is dominated by round-trip latency,
not by compute. Local and remote reads never depend on each other.

1. **Local ground truth.** `date`, `whoami`, `hostname`, `uptime`, `free -h`, `df -h /`.
   Then the runtime: gateway state file, process list, `hermes profile list`.
   Read `gateway_state.json` for `gateway_state`, `platforms`, `served_profiles`,
   `code_version`, `active_work`, `parked_profiles` — that one file answers "is my own
   control plane alive and on what".
2. **Remote service state, in one ssh call.** Prefer a single ssh invocation that
   prints `systemctl is-active` for every known unit, the listening sockets, and disk —
   not one ssh per service. Confirm the host answers at all first; a host that does not
   answer is a headline, not a footnote.
3. **Public path, in one loop.** Probe every known vhost with `curl -s -o /dev/null -w
   '%{http_code}' -m 8`, printing host and code on one line each. Do not use `-I` alone:
   some origins reject `HEAD` while serving `GET` fine.
4. **Reconcile nginx to reality.** Read `proxy_pass` targets out of the enabled vhosts
   and probe each upstream directly. A vhost whose upstream does not answer is a real
   finding; a vhost that is absent for a service that should be live is a bigger one.
5. **Panel-backed estate.** List servers, then snapshot each. Report name, live memory,
   CPU, uptime, and disk — and convert uptime to hours or days in the report; raw
   millisecond uptimes are unreadable. A short uptime is evidence of a recent restart,
   which is worth stating.
6. **Control-plane records.** Check the coordination/registry paths and the kanban and
   projects databases. Record absence and emptiness explicitly.
7. **Capability and curation state.** Skill count plus verifier result; memory file sizes
   against their caps; cron jobs with `last_status`; backup archives with sidecar hashes.
8. **Cleanup pass.** Confirm what you created this turn (scratch files, temp auth
   cookies) and remove it. Report the removal. The owner requires this every session.

## Answer shape

```
## Who/where I am          — runtime, host, capacity, one line
## What's live and healthy — grouped by host/domain, each with its evidence kind
## Broken / drifting       — each with state, since-when, and what is actually wrong
## What I don't have       — missing records, absent history, empty control plane
## My own state           — skills/verifier, memory budget, cron, backups
## Cleanup                — what was created and removed
**Then: 2-4 prioritized next actions, as a question.**
```

Close by asking which action to take, ordered by consequence. Do not bundle a
recommendation into a completed action — the sweep is read-only and stays read-only
until the owner picks something.

## Pitfalls

- **Do not trust a path the constitution names as if it exists.** Verify with `ls` on
  each host before citing it. A doctrine file describes intent; only the filesystem
  describes state.
- **Do not read a skill's prose as current state.** A live-ops skill that still describes
  a service as a live development build may be months stale; the host is the authority.
  When the skill and the host disagree, fix the skill in the same session.
- **A service in a `failed` state with a `timeout` result is a stop-path defect, not just
  a stopped service.** Report both the state and the reason; a bare "it's down" hides the
  fact that a restart will likely hang again.
- **Do not scan the whole filesystem for records.** `find /` for a config directory costs
  minutes and trips permission errors that look like findings. Check the named paths,
  then the two or three conventional roots, then stop.
- **Convert units before reporting.** Uptimes, byte counts, and memory in GiB — the owner
  reads a report, not a raw JSON payload.
