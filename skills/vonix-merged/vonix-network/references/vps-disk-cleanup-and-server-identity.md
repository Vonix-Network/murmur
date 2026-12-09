# VPS disk cleanup + server-identity verification (servercheap)

When WeedMeister says "storage is at N%, clean up" or "delete all the X servers
except Y", this is the playbook. Two hard-won lessons dominate: **verify server
identity from the live system before deleting anything**, and **tier deletions by
regenerability so the safe wins go first**.

## Scope discipline (operator rule, restated every cleanup)

- "This VPS/this server only" means the LOCAL box: `/root`, `/var`, `/tmp`, local
  Pterodactyl volumes under `/var/lib/pterodactyl/volumes/`, local Docker.
- The Pterodactyl **MUX** (`mcp_pterodactyl_*` / `pterodactyl_mux` MCP) lists
  servers on OTHER nodes. Those are OUT of scope for a "this VPS" cleanup even
  though they show up in `list_servers`. Do not delete or touch them.
- The local ptero panel volumes and the MUX server list are DIFFERENT systems.
  Never reconcile "delete servers on the local panel" against the MUX list.

## Server-identity verification — DO THIS BEFORE ANY DELETE

The operator's memory of names/ports is often wrong or imprecise (in this session:
"Liminal Industries on 25565" → actually a *different* volume than the 22G one I
first assumed; the 22G volume was a STOPPED Linggango test server). Panel metadata
lied too (`disk=0MB` was stale cache). Trust the live system in this order:

1. **What's actually running + its port binding:**
   ```bash
   docker ps --format '{{.Names}}\t{{.Status}}\t{{.Ports}}'
   ss -tlnp | grep -E ':(25565|2556[0-9])'
   ```
   A volume whose container shows `Created`/`Exited` (not `Up`) is STOPPED — safe
   candidate. `Up` = live, never touch.

2. **The server's own identity, from inside its volume:**
   ```bash
   v=/var/lib/pterodactyl/volumes/<uuid>
   grep -iE 'motd|level-name|server-port' "$v"/server.properties
   ```
   `motd=Vonix - Liminal Industries` is how the LIVE production server was finally
   identified — NOT by panel name, NOT by folder name, NOT by port assumption.
   (Note: the internal `server-port` in server.properties can differ from the
   external panel allocation port — the docker-proxy mapping is authoritative for
   what players connect to.)

3. **Real resource use (panel disk column is unreliable):** use the utilization
   API (`get_server_utilization`) or `du -sh` on the volume, not the panel's cached
   `disk=` field which can read `0MB` on a live 68G server.

4. **Cross-check panel allocation IP:port** (`list_allocations`) — if it 404s on
   the local panel route, that server lives on a different node (MUX/external).

**Rule: if identity is not 100% confirmed from the live system, treat the server as
LIVE and ask.** Deleting a ptero volume is irreversible world-loss. In this session
the operator corrected the identity assumption THREE times — each `clarify` round
was worth it. Never batch-delete "all servers except X" on a fuzzy name match.

### Deleting a stopped ptero server cleanly
`rm -rf` on the volume reclaims space immediately but leaves a **ghost server
record** in the panel DB. The clean path is to delete through the panel (removes DB
row + volume together). If the panel is the out-of-scope MUX, either leave the
volume for the operator to delete via UI, or `rm -rf` the volume and tell them to
clear the ghost entry themselves. Let the operator choose.

## The `overlay` df-lines question ("what are these 5 identical 193G/144G lines?")

`df -h` shows one `overlay` line per RUNNING container, each reporting the SAME
`Size/Used/Avail` as the host disk. This alarms operators but is **not extra usage**:

- An overlayfs mount is a layered VIEW (read-only image layers + a thin writable
  layer), not a copy. The Used/Avail columns just echo the host `/dev/sda1` it sits on.
- Prove it: `df -h --output=source,fstype /var/lib/docker/rootfs/overlayfs/*` — all
  resolve to the one `ext4` device.
- Real per-container footprint = the writable layer only (KB–MB). Confirm with
  `docker ps --size` (shows `73.7kB (virtual 476MB)` shape — the small number is real).
- Total real Docker on-disk footprint is what `docker system df` reports, not the
  sum of the df overlay lines.

## Reclaimable-space tiers (safest first)

Verify each with `du` / mtime / service-reference check before deleting.

1. **Regenerable caches (zero risk):** `~/.gradle/caches`, `~/.npm/_cacache`,
   `~/.cache`, Rust `target/` dirs of services already deployed to `/opt`, node_modules
   of NON-live projects. **Before deleting a `target/` or `node_modules`, confirm the
   project isn't run directly from source** — e.g. `vonix-ai-ops-web` has systemd
   `ExecStart` running Next straight out of `/root/DEV/.../node_modules`, so its
   node_modules is LIVE. Check `systemctl show <svc> -p ExecStart,WorkingDirectory`.
2. **Docker:** `docker builder prune -af`, `docker image prune -f`,
   `docker volume prune -f` (only removes volumes with NO attached container).
3. **journald:** `journalctl --vacuum-size=200M`.
4. **Superseded build copies in `/root/staging`:** old versioned modpack builds
   (`linggango-6.5.2/6.5.3` when deployed is `6.5.4`). Keep the current version + any
   small config/ref dirs.
5. **Loose scratch dirs in `/root`:** old `test-*`, `*-work`, `liminal-*` experiment
   copies. **Confirm no service references first:**
   ```bash
   grep -rl "/root/<dir>" /etc/systemd/system /etc/nginx 2>/dev/null
   ```
   Anything named like a production server (`liminal-*`, `linggango-*`) → get explicit
   OK even after confirming no refs.
6. **`/tmp`:** but PROTECT active-work scratch. In this session `/tmp/tecton-*` and
   `/tmp/borrow` were the operator's live sprint — do not touch. Ask what's active.

## Pitfalls learned

- **`/var/lib/containerd` looked like a separate 12–14G k8s stash — it's the `moby`
  namespace = Docker's own backing store.** No kubelet, no k8s.io images, no tasks
  (`ctr -n k8s.io images list` empty, `ls /var/lib/kubelet` absent). It overlaps
  Docker's usage; NOT independently reclaimable. Don't `ctr prune` it.
- **`/var` was bigger than `/root`** (68G vs 84G here, but the surprise was `/var`
  hosting the 23G live ptero volumes). Always `du --max-depth=1 /` early; don't assume
  the home dir is the offender.
- **Everything looked "recent" (max ~26 days)** because the box was set up recently —
  so "stale" meant *superseded* (old versions of the same pack), not truly abandoned.
  Read the age signal in context of box age.
- **Mass-delete bursts trip the security scan** ("[CRITICAL] Mass file deletion").
  Expect an approval prompt when rm-ing many dirs in a short window — this is normal;
  the operator approves it.
- **Report format the operator likes for cleanup:** running before/after
  `df -h /` line, a compact table of what/size freed, an explicit "left untouched
  (per your rules)" list, and the single biggest remaining lever as a follow-up
  offer. Short, pass/fail-flavored, files+numbers.
