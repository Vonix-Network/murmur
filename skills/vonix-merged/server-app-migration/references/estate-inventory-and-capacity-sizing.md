# Estate inventory and capacity sizing

Load for a **full-server migration**: "migrate the whole server to the new box",
"this new VPS replaces the old one". A single-app move does not need this pass.

The output of this pass is a decision the owner makes — resize, subset, or split —
not a transfer. Do all of it read-only and get the verdict to the owner before
moving a byte.

## 1. Connectivity and trust topology

```bash
# What actually terminates TLS and reaches the origin?
ss -tlnp | grep -E ':80|:443'
# Any tunnel/overlay instead of direct ingress?
systemctl list-units --type=service --state=running | grep -iE 'tunnel|cloudflared|wireguard|tailscale'
```

A tunnel client (e.g. `cloudflared`) means ingress is not plain A-record DNS, and
cutover may be a tunnel-config change rather than a DNS change. Establish which,
because it changes the rollback path.

## 2. Estate enumeration — derive the list, do not recall it

```bash
# Every vhost and what it points at
for f in /etc/nginx/sites-available/*; do
  [ -f "$f" ] || continue
  printf '%s\n' "--- $(basename "$f")"
  grep -hoE 'server_name [^;]+|proxy_pass [^;]+|^[[:space:]]*root [^;]+' "$f"
done

# Upstream ports -> owning process
ss -tlnpH | awk '{print $4, $6}' | sed -E 's/users:\(\("?([^",]+).*/\1/' | sort -u

# Enabled custom units (filter the distro noise in the shell, not by eye)
systemctl list-unit-files --type=service --state=enabled --no-legend | awk '{print $1}'
systemctl list-units --type=service --state=running --no-legend | awk '{print $1}'

# Containers and named volumes
docker ps -a --format '{{.Names}} | {{.Image}} | {{.Status}} | {{.Ports}}'
docker volume ls --format '{{.Name}}'
```

For each custom unit capture its contract before planning anything:

```bash
systemctl cat <unit> | grep -E '^(ExecStart|WorkingDirectory|User=|EnvironmentFile|Environment=)'
```

`WorkingDirectory` + `ExecStart` identify the deployed tree; `EnvironmentFile`
identifies where that service's secrets live. Both are needed for the plan and
neither can be guessed from the service name.

**A vhost config whose default file still holds the domain is easy to miss.** If
one server block owns several hostnames, enumerate its `server_name` list rather
than reading only the first match — and check for a `default` file that shares a
name with a real vhost, which is a live config and not a distro leftover.

## 3. Resource attribution (the number that decides feasibility)

```bash
awk '/^MemTotal|^MemAvailable/{printf "%-14s %8.2f GB\n", $1, $2/1048576}' /proc/meminfo
uptime; nproc; swapon --show; cat /proc/pressure/memory

# Per-unit resident cost
for u in <custom units>; do
  p=$(systemctl show "$u" -p MainPID --value 2>/dev/null)
  if [ -n "$p" ] && [ "$p" != 0 ]; then
    awk -v u="$u" '/VmRSS/{printf "%-34s %6d MB\n", u, $2/1024}' "/proc/$p/status"
  else printf '%-34s %s\n' "$u" inactive; fi
done
```

- **Sum of per-service RSS is an upper bound** (shared pages counted per process).
  `MemTotal - MemAvailable` is authoritative. Report both, labelled — a reader who
  sees only the sum concludes the box needs 40% more than it does.
- **Do not let kernel threads into a PSS/RSS ranking.** An unfiltered per-pid scan
  surfaces `kworker/*` and can dominate the sorted output; they are not your
  estate. Filter to services you inventoried.
- Two engines coexist more often than expected: a legacy **MySQL/MariaDB** for a
  panel plus PostgreSQL for the app means sizing both, and MySQL's default
  allocation is large and non-obvious.
- Non-negotiable per-engine requirements belong in the report as hard floors: a
  database that needs `shared_buffers` + connection memory cannot be scaled below
  its floor no matter how small the rest is.

## 4. Classify disk, then exclude the regenerable majority

```bash
df -h /
du -sh /var/www/* /opt/* /var/lib/* 2>/dev/null | sort -h | tail -40
docker system df
```

Split every large tree into **payload** vs **regenerable**:

- Exclude browser/runtime downloads, module caches, package-manager stores,
  tooling AppImages, and language build caches. These are routinely the largest
  entries and are pure noise in a transfer estimate.
- Exclude **release archives and `.bak-*` copies** in the size report — say how
  much they are and that they are optional, rather than folding them into the
  payload.
- **Docker `docker system df` reports local volumes as ~100% "reclaimable".**
  That figure includes live database volumes backing stateful containers. Treat it
  as a candidate signal only; pruning them is data destruction.
- Count agent/CLI state directories honestly (an agent home can be tens of GB and
  is often the single largest item). It is durable state, not cache.

## 5. Unversioned-tree discovery — the actual risk finding

```bash
for d in /opt/*/ /var/www/*/; do
  [ -d "$d/.git" ] && continue
  printf '%-46s %s\n' "$d" "$(du -sh "$d" 2>/dev/null | cut -f1)"
done
```

For each, resolve whether it is live (referenced by a unit or vhost) and whether
it exists anywhere else — a remote, a local clone, an archive. A **live tree with
no remote** is a single point of loss: if the source host dies before the transfer
completes, that service is gone. Rank those first in the report and recommend
archiving them independently of the migration schedule.

Do not report a tree as "backed up" because a similarly-named repo exists —
confirm the remote actually contains that lineage.

## 6. Report shape (owner-facing)

Lead with the blocking finding and its numbers, then the workable detail. One
labelled table of source vs destination (cores, RAM, actual used) is worth more
than prose. Then, in order:

1. **Verdict and the binding constraint**, with both boxes' measured numbers.
2. **Hard floors** that cannot be scaled away (per-engine minimums).
3. **What is artifact-ready vs what cannot be pushed** (databases, foreign arch).
4. **The unversioned single-points-of-loss**, named with paths and sizes.
5. **Transfer set total, excluding regenerable caches** — and say what was
   excluded so the number is auditable.
6. **Named options** the owner chooses between (resize / subset / split), each
   with its consequence stated plainly.
7. **What can proceed safely meanwhile** (read-only inventory, cert issuance,
   a dump-and-restore rehearsal on the small target) so the session is not idle
   while the decision is pending.

Close with the standing status/evidence/needs-info triad this owner expects, and
name explicitly that production was untouched and no DNS changed.
