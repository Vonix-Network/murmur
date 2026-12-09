# Migrating Hermes (or a project set) between machines

Use when the user is switching computers/VPS, "moving my Hermes to a new box",
"get my agent to talk to my old agent", or wants a server's data copied over
SSH/SFTP. Decide the transfer method FIRST, then scope, then move.

## Method decision — do not reach for A2A

- **Agent-to-agent (A2A)** is for live, ongoing agent collaboration between two
  running, reachable instances. It is almost never the right tool for a one-time
  machine switch. A2A needs the source box running and exposing an endpoint with
  credentials for the peer. Say so plainly and steer to a bulk copy instead.
- **`hermes backup` + `hermes import`** is the whole-install path only when the
  source has enough free space for the archive and the owner wants the entire
  install, including config, credentials, memories, skills, sessions, cron, and
  profiles. Do not use it for a skills-only import or a nearly-full source.
- **`hermes profile export` / `hermes profile import`** when only one profile moves.
- **`rsync`/`sftp`** when the user wants a *subset* (projects only, code only) or
  when the source cannot produce an archive (see the disk-space pitfall).

## Native Windows + Google Drive for desktop project migration

Use this lane when the owner is moving WSL projects/work folders to native Windows and has selected the official Google Drive for desktop client. This is a **project/work-folder** migration, not a Hermes whole-install import.

1. **Pin scope and denied data first.** Record the WSL UNC source, the exact DriveFS destination, included roots, and denied classes. For this user's lane, deny the WSL Hermes home, Hermes profiles/sessions/config/auth/state, `.ssh` and SSH key material, credential directories, `.env`/auth files, certificates, and agent caches. Do not silently exclude normal project build outputs or caches that the owner asked to preserve; exclude only the explicitly denied classes.
2. **Preflight the destination.** Verify the DriveFS folder is writable, inspect any existing scope marker, and confirm the source remains available. Treat `G:\` free bytes as local DriveFS behavior, not proof of Google cloud quota. Record local filesystem read-back separately from cloud-sync completion.
3. **Use an immutable scope marker.** Store a JSON marker beside the destination containing source, destination, included roots, excluded files/directories, and `source_preserved=true`. Compare semantic JSON fields on resume; do not reject a safe resume only because formatting or timestamps changed.
4. **Copy with resumable Robocopy.** Use `/E /Z /COPY:DAT /DCOPY:DAT /XJ /FFT /R:3 /W:10`, explicit `/XF` rules for denied filenames, and explicit `/XD` rules for denied directories. Keep the source untouched. Robocopy codes below 8 are transport-level success only; they do not accept the migration.
5. **Launch from a Windows context.** From WSL, start PowerShell with a Windows working directory rather than using `cmd.exe start` from a UNC current directory:

   ```powershell
   $script = 'C:\Users\<user>\AppData\Local\VonixMigration\copy-wsl-projects.ps1'
   Start-Process -FilePath 'powershell.exe' -WorkingDirectory 'C:\Windows' `
     -ArgumentList @('-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',$script) `
     -WindowStyle Hidden -PassThru
   ```

6. **Recover after interruption safely.** If the gateway restarts or the launcher result is uncertain, do not replay the old command blindly. First read live migration/Robocopy processes, state files, logs, destination counts, scope marker, and forbidden residuals. Only an explicit owner resume authorizes a fresh bounded run; reuse the existing destination and scope marker rather than deleting or restarting from zero.
7. **Verify independently.** After the copy process exits, run a separate read-only Robocopy `/L` comparison over the same roots and exclusions. If differences remain, perform at most one bounded catch-up pass, then compare again. Scan the destination for denied files and directories, including `.hermes`, `.ssh`, `hermes_home`, credential directories, key/certificate/public-key patterns, and exact known private-key names.
8. **Report progress without contention.** Use one watcher, not repeated manual polling. Check at the owner-selected interval (for example `sleep 120`) and report the active root/PID plus recent log progress. Do not run repeated full recursive size scans while a large DriveFS copy is active.
9. **Keep acceptance boundaries explicit.** A successful Robocopy pass and local DriveFS read-back do not prove Google cloud synchronization. Require an independent DriveFS sync-status or web-side read-back before calling the cloud backup complete. Never uninstall WSL, delete source data, or claim cutover readiness until copy, protected-data exclusion, Windows Hermes setup, server access, and cloud-sync gates all pass.

## Procedure

1. **Establish access before planning.** Generate a key in the environment that
   will do the transfer (in WSL, generate in WSL — not Windows; Windows OpenSSH
   keys live under `C:\Users\<name>\.ssh\` and are a different keypair):
   `ssh-keygen -t ed25519 -N "" -C "<user>@<host>" -f ~/.ssh/id_ed25519`, then
   install the `.pub` on the target with `ssh-copy-id -p <port> <user>@<host>`
   (or append to `~/.ssh/authorized_keys` by hand, `chmod 600`).
   Test key-only: `ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new <user>@<host> 'hostname; whoami'`.
2. **Never print or transmit the private key.** The `.pub` and its fingerprint
   (`ssh-keygen -lf`) are safe to show. In a multi-user chat (Discord/Slack),
   `.env`, `auth.json`, and backups carry secrets — keep them inside the move and
   say so; never echo a secret value back into chat.
3. **Ask for host, port, user, and direction (`pull` vs `push`) — do not guess.**
   A bare "yes" or "done" is not connection detail; state exactly which fields
   are still missing instead of assuming defaults.
4. **Scope BEFORE moving anything.** Enumerate the source: `df -h /`, top-level
   dirs, `du -sh */ | sort -h`, and `find <dir> -maxdepth 4 -name .git -type d`.
   Present the buckets with real sizes and let the user pick. "Pull everything"
   is the failure mode — the user will often veto it.
5. **Prefer `git clone` for repos with remotes.** If a project has an
   `origin`/`github` remote, clone it fresh on the new machine and transfer only
   uncommitted work + branch state. Copying a dirty tree over SFTP is slower and
   drags build artifacts.
6. **Classify bulk before proposing exclusions.** Measure caches, sessions, build outputs, backups, and dated trees separately; a scratch cache or dated snapshot can contain unique world data. If the owner says *all data*, do not silently exclude `node_modules`, `build/`, `dist/`, `.gradle/`, or any cache. Present individually measured, demonstrably regenerable candidates for an explicit scope decision; preserve a restorable copy of anything not proven dispensable.
7. **Transfer and verify.** `rsync -a --info=progress2` (resumable) into a
   staging dir like `~/migrate/<name>/`; then verify file counts/sizes match the
   source before reporting success. Do not consume a declared total as proof —
   re-count.
8. **Learn the source box's own Hermes.** If the old machine ran Hermes, its
   `~/.hermes/` holds the domain knowledge (memories, skills, session history).
   Reading it is usually richer than reverse-engineering from the server config —
   use it to ground any follow-up work (see `## Using a source box's Hermes`).

## Freezing and applying a profile candidate (hard-won discipline)

**A freeze is only a freeze if you stop writing to the artifact.** Opening a frozen
candidate's `state.db` with SQLite — *even read-only* via `file:...?mode=ro` —
**creates `state.db-shm` and `state.db-wal`**. Those extra files change the file
count, the byte total, and therefore the tree digest, so you will publish a pin that
no longer describes the artifact. Hash with plain byte reads (`sha256sum`,
`Get-FileHash`) only, and re-verify the digest immediately before handing it to a
reviewer. A reviewer who recomputes will catch this; assume they will.

**Import live SQLite DBs with the backup API, from a native interpreter, while the
owner of the DB is not writing.** Three traps in order of how they bite:
- Copying a live DB file byte-wise can capture a torn snapshot. Use
  `sqlite3.connect(src).backup(dest)`.
- Running that import from WSL against a `/mnt/c` path fails with
  `sqlite3.OperationalError: disk I/O error` — DrvFs locking is not real NTFS
  locking. Run it from a **native Windows** interpreter instead.
- Writing a large DB into a file the running gateway holds open **blocks its event
  loop**, trips the liveness watchdog, and kills the gateway with exit code 75,
  taking every profile's cron down with it. Prefer importing before the target is
  served, or accept that a live import is a service-affecting operation.

**The scope record must explain every payload file.** A marker listing only the
roots you *meant* to include is not enough — `.curator_backups/`, `.hermes_history`,
`channel_directory.json` and similar ride along and will be correctly reported as
unexplained. Enumerate what is actually present, and describe auxiliary trees
accurately (an `mcp-source` holding `audit.jsonl`/`README.md` is not "source only").

**Cutover sequencing for messaging.** Two gateways must never hold one bot token.
Stop and disable the source gateway (`systemctl --user stop/enable` on the unit —
note a WSL distro that idles out and reboots can relaunch an *enabled* unit before
your `disable` lands, so re-check `is-active` afterwards) *before* enabling the token
on the destination. Park the token in the destination `.env` in an inert commented
form until that moment, so an incidental reconcile cannot start a competing adapter.

**A copied profile is NOT inert — importing one can arm its scheduler.** Importing a
profile brings `cron/jobs.json` with it, and `cron.catch_up_missed` will happily fire a
catch-up burst for every missed window the copied jobs think they owe. A freshly
imported seat can therefore execute dozens of runs within the first hour, delivering
whatever those jobs deliver. Observed on a real import: 28 executions in one hour, three
of them attempting to post to a messaging platform the new profile did not have, and
Linux-path watcher scripts that no-op on Windows only by luck of the platform.

**Neutralise the scheduler BEFORE the profile becomes scheduler-visible:** empty
`cron/jobs.json` (or move it aside) as part of the import step, not after. Keep the
source's copy for cutover. Two related checks: confirm the imported seat has no
messaging tokens (a job that can deliver will deliver), and treat "no jobs listed" as
the acceptance evidence — `hermes -p <profile> cron list` should report none.

**Seats are inert only if you make them inert.** A registered profile is immediately
eligible for gateway serving, cron ticking and routing. If a migrated seat is meant to
sit dormant until the owner activates it, that dormancy has to be established
deliberately and verified, not assumed from the fact that nobody has used it yet.

## Pitfalls

- **`hermes backup` writes a zip on the SOURCE — it fails on a full disk.** Check
  `df -h` first. On a source at/near 100%, do not create an archive there; stream
  with `rsync`/`sftp` instead (they need no source-side scratch space).
- **Never infer the largest Hermes directory.** Measure `sessions/`, `cache/scratch/`, `tools/`, skills, and other top-level trees independently; scratch may dominate and may hold unique artifacts. Offer config + skills + memories without sessions only when the owner explicitly wants knowledge rather than a full backup. `hm-portable.sh export --include-sessions` exists for the portable-script route, but an all-data migration must account for history and all non-recreatable scratch contents.
- **Inspect an existing destination before importing.** `hermes import` overwrites files in the Hermes home and auto-backs-up the existing home first. On WSL→native Windows, detect the native CLI, Desktop, active gateway, and free destination space independently; paths, virtualenvs, scheduled tasks, SSH keys, and MCP subprocess commands are OS-specific. Keep source and destination gateways from competing for one messaging token during handoff. Run `hermes setup` or `hermes doctor`, then a real user-path check on the destination before claiming migration.
- **Do not infer what a dated dir is from its name.** `du` it and read inside
  before proposing to move or skip it; delivery/build snapshots look like source.
- **Never delete source data to "free space" during a migration** without explicit
  confirmation — copy first, verify, then discuss cleanup.

## Using a source box's Hermes for knowledge transfer

A Hermes home on the old box is not a query endpoint — you cannot "ask" it over
SSH. Read its knowledge directly instead:

- `~/.hermes/memories/MEMORY.md` and `USER.md` — durable facts and preferences.
- `~/.hermes/skills/` — `grep -ril` for the product/domain to find the relevant
  skill tree; read the `project-locations`/routing skill and any
  `canonical-*`/boundary references first — they encode prior hard-won decisions.
- `~/.hermes/sessions/` / `state.db` — transcript history when you need "why".

### Skills-only import from a source Hermes

When the owner wants the old Hermes's domain knowledge locally but not its identity,
credentials, or runtime state, transfer only the skill tree.

1. **Check source headroom first.** Run `terminal(command="ssh -o BatchMode=yes <user>@<host> 'df -h /'", timeout=30)`. If the source is near full, never run `hermes backup`, `tar`, or another source-side archive; stream with `rsync`.
2. **Use an additive, one-way sync.** Run:
   ```text
   terminal(
     command="rsync -a --ignore-existing --prune-empty-dirs --exclude='.*' --exclude='__pycache__/***' --exclude='*.pyc' -e 'ssh -o BatchMode=yes -o ConnectTimeout=12' <user>@<host>:<source-hermes-home>/skills/ ~/.hermes/skills/",
     timeout=180,
   )
   ```
   `--ignore-existing` preserves target-local versions and this import MUST NOT use `--delete`.
3. **Keep protected state out of a skills-only pass.** Do not copy `.env`, `auth.json`, `config.yaml`, `profiles/`, `sessions/`, gateway state, backups, or `SOUL.md`. These are separate, environment-specific scopes; replacing them can leak credentials or change identity/routing.
4. **Treat source memory as reference, not a blind overwrite.** Read `<source-hermes-home>/memories/MEMORY.md` and `USER.md`, then promote only stable, non-secret facts to the target's proper memory/profile/skill owner.
5. **Verify the import at file and catalog level.** Re-count source and target non-archive `SKILL.md` manifests; compare SHA-256 for regular files inside imported skill directories without printing file contents; run `terminal(command="hermes skills list", timeout=120)` and `terminal(command="hermes doctor", timeout=180)`. Report missing files, preserved same-path collisions, and doctor warnings separately from imported skill health.

Done when every scoped source skill file is present or an explicit mismatch is reported,
the target catalog lists the imported skills, and no protected source state was copied.

### Reconciling `-backup` / `-snapshot` renamed sibling repos before a cutover

A bulk server sweep ("push everything on this box to GitHub") frequently creates NEW
repositories with a suffixed name rather than pushing to the project's existing repo —
`<project>-vps-backup`, `-snapshot`, `-migrated`. Never read the suffix as "the
disposable copy". Verify per pair before proposing any deletion, because the suffixed
repo is often the *newer* one, and it is sometimes the **only** copy of that work.

For each `<project>` / `<project>-vps-backup` pair, classify before touching anything:

```bash
# 1. Same-project check: is one an ancestor of the other, or are they unrelated?
git -C <a> merge-base --is-ancestor $(git -C <a> rev-parse HEAD) $(git -C <b> rev-parse HEAD) && echo "b ahead"
git -C <b> merge-base HEAD $(git -C <a> rev-parse HEAD) >/dev/null 2>&1 || echo "UNRELATED HISTORIES"
# 2. What work does the suffixed repo actually hold?
git -C <b> rev-list --count $(git -C <a> rev-parse HEAD)..HEAD
git -C <b> diff --stat $(git -C <a> rev-parse HEAD) HEAD | tail -5
```

Three outcomes, three different actions:

- **Ancestor (clean fast-forward):** the suffixed repo descends from the plain one. Fast-forward the plain repo and record the prior SHA for rollback.
- **Unrelated histories, no common ancestor:** the sweep re-initialized git rather than pushing to the existing repo. There is nothing to merge mechanically — see the graft step below.
- **Identical HEADs:** the only true duplicate. Still do not delete during a migration window.

Two git mechanics that break the obvious commands:

- **`git fetch` treats a sibling path as a remote name, not a filesystem path.**
  `git -C <a> fetch ../<b> <branch>` fails with `does not appear to be a git
  repository` — an absolute path avoids the ambiguity: `git -C <a> fetch
  "$PWD/<b>" <branch>`.
- **`git fetch` writes to `FETCH_HEAD`, not a branch.** To make the suffixed
  repo's history reachable from the plain repo without touching its checked-out
  branch, fetch into an explicit ref:
  `git -C <a> fetch "$PWD/<b>" <branch>:refs/heads/recovery/vps-<date>`.
  This preserves existing branch history, loses nothing, and is the correct
  action when a merge is unsafe — do not graft it onto the live branch.

**Prefer preservation over cleanup whenever a cutover is near.** A suffixed repo
whose plain-named counterpart does not exist (`<project>-vps-backup` with no
`<project>` repo) is the sole remote copy — deleting it is data loss, not hygiene.
Defer pruning until the new host is confirmed authoritative, and give the owner the
count of repos that are the only copy before they decide.

Also check for repos whose plain-named counterpart exists only as a LOCAL tree on
the old box: those often hold uncommitted work that the bare repo name implies is
already pushed. Report them as a separate "will not survive the cutover" list.

## Building and applying a profile candidate — freeze discipline

- **Hash with plain byte reads; never open the candidate's SQLite DB, not even
  read-only.** SQLite creates `-shm`/`-wal` sidecars next to a WAL database the
  moment it is opened, so a `?mode=ro` open during "just verifying" adds files to
  the frozen tree and silently invalidates the digest you already published. Copy
  the database out first if you genuinely need to query it.
- **Anchor rsync excludes or they apply at every depth.** A bare `--exclude 'tools/'`
  also strips any *nested* directory of that name — including a skill directory —
  with no error. Use a leading slash (`--exclude '/tools/'`) to anchor to the
  transfer root, and reconcile counts afterwards.
- **Reconcile counts, and expect archive duplicates.** A `SKILL.md` count above the
  catalog's skill count usually means archived duplicates (e.g. under
  `skills/.archive/`), not migration loss. Confirm those duplicates exist in the
  *source* before reporting a mismatch either way.
- **Snapshot live databases through SQLite, not the filesystem.** A running gateway
  holds `state.db` open and is writing it; a plain file copy can tear. Use the
  SQLite backup API (`src.backup(dest)`) for a consistent snapshot.
- **Run SQLite work from the native OS.** Doing it across a WSL→`/mnt/c` (DrvFs/9p)
  mount raises `disk I/O error` on a database that is perfectly healthy natively.
- **An open DB file cannot be unlinked** — `rm`/`mv` replacement fails with
  permission denied while a service holds it. Write the snapshot *into* the live
  database with the backup API instead of swapping the file.
- **Never push a large DB write into a DB the live gateway holds open.** A
  multi-hundred-MB backup blocks the gateway's event loop, trips its liveness
  watchdog, and kills the gateway — taking every other profile's cron down with it.
  Do it while the gateway is stopped, or expect to be restoring it afterwards.
- **A multiplexed gateway auto-adopts a newly created profile**: it starts serving
  it, opens its `state.db`, and will connect any messaging adapter that profile's
  env enables. Creating a profile is therefore not an inert operation.
- **Sequence the cutover in one direction only:** build and verify the destination
  profile *first*, stop the source service *second*, enable the destination's bot
  token *last*. Two live gateways holding one bot token collide — hold the token
  back (leave it inert and reversible, value intact) until the source is down.
- **The scope record must explain every payload file, or an independent verifier
  will rightly reject it.** Enumerate every class actually present, including
  dotfiles and dot-directories (`.curator_backups/`, `.hermes_history`, routing and
  cache JSON). A payload file the record does not account for is indistinguishable
  from an unexplained injection, and a reviewer blocking on ~2000 of them is
  reporting a documentation gap, not a false positive.
- **Tell the independent verifier not to open the candidate's SQLite DB either.**
  A verifier that runs even a `?mode=ro` query to "just count tables" recreates
  `-shm`/`-wal` and then fails its own denied-class scan. Put the prohibition in the
  review brief, not only in your own procedure — and when a verification pass does
  mutate the artifact, re-freeze and re-verify rather than defending the old pin.
- **A frozen artifact invalidated by your own later reads is a re-freeze, not an
  argument.** If verification steps touched the tree after the freeze, the pin no
  longer describes the artifact; regenerate manifest and digest before reporting,
  and confirm the new digest reproduces the same content rather than assuming it.

## Inventorying custom tooling (MCP servers, plugins, skills) before a move

When the ask is "what custom tools/MCP servers did we build", inventory the
source home from the config outward — do not guess from directory names. One pass
of the top-level `~/.hermes/` tells you almost nothing; the actual tooling is
distributed across three places:

```bash
# 1. Declared MCP servers (the authoritative list) — parse, don't eyeball
python3 - <<'PY'
import yaml
d = yaml.safe_load(open("/root/.hermes/config.yaml")) or {}
for n, s in (d.get("mcp_servers") or {}).items():
    print(n, s.get("command"), s.get("url"), list((s.get("tools") or {}).get("include") or []))
PY
# 2. Plugins: ~/.hermes/plugins/*/plugin.yaml (name/version/description/kind)
# 3. Profiles: ~/.hermes/profiles/*/config.yaml — each profile has its OWN
#    mcp_servers + plugins; the default profile's list is not the whole story
```

The custom MCP *server code* usually lives OUTSIDE `~/.hermes/` (e.g. `/opt/<name>-mcp/`),
with a dedicated venv. Grep the config for the `args:` path to find it. Note which
servers are registered **more than once** (different panels/instances of the same
server) and which are enabled in a non-default profile only.

## Porting a self-authored MCP server to a new box

For each custom server you find, derive setup from its own code — env var names,
entrypoint, tools — rather than from memory:

```bash
# every env var the server reads (this IS the setup contract)
grep -oE 'os\.(environ\.get|getenv)\(["'"'"'][A-Z_]+["'"'"']' server.py | grep -oE '[A-Z_]+' | sort -u
# how it authenticates
grep -nE 'Authorization|Bearer|X-Api|base_url|https://' server.py
# the __main__ block usually prints required vs optional vars and exits if missing
sed -n '/if __name__/,$p' server.py
```

- **Required vs optional is enforced in code, not in config.** Look for the
  `__main__` guard (`required_vars = [...]`, `sys.exit(1)`) — it names the true
  minimum; everything else is optional with a default.
- **Reproduce the venv**: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
  Record the source interpreter's Python version — a 3.14 venv on the old box may
  need a `tomli` fallback on a 3.11 host (guarded in requirements as
  `python_version < "3.11"`, harmless either way).
- **`${VAR}` in the MCP `env:` block is resolved from the Hermes env store, not
  inlined.** Copy the reference, never a literal value. Keep the config snippet's
  `${VAR}` shape when re-registering.
- **A server that refuses `${...}` literally** (some server code nulls a key that
  starts with `${`) needs the resolver to actually supply a real value — a config
  that passed `${KEY}` but never populated `KEY` boots with the feature silently off.
- **Migrate the declared `tools.include` allowlist too.** A server can implement
  N tools while the config exposes a read-only subset (prod) vs the full set (a
  privileged profile). Copy the registration per-instance, not just once.

Full worked example (Pterodactyl + CurseForge MCPs — env contracts, tool lists,
config snippets): `references/self-authored-mcp-porting.md`.

Before proposing an architecture change to the source system, check whether the
prior agent already recorded a ruling against it (e.g. "these projects must stay
separate"). Surface that doctrine to the user rather than silently contradicting
it — the separation was usually deliberate, and the reason is often in MEMORY.md.

## ## Pulling a `providers:` block from another Hermes install

When the ask is "pull the providers from the old Hermes config", do NOT hand-copy
the block into config.yaml (one stray indent corrupts the live gateway). Extract
it from the source and re-apply through `hermes config set`, one provider at a time.

1. **Pull the block, redacting as you go.** `providers:` sits near the top of
   config.yaml. Stream just that region and mask secrets in-flight so a key never
   lands in the transcript:
   `ssh <host> 'sed -n "4,115p" /root/.hermes/config.yaml' \
     | sed -E "s/(api_key|token|secret|password)[:=] ?\"?[^\"]*\"?/\1: ***MASKED***/gI"`
   Find the true line range with `grep -n "^providers:"` first — it is config-size
   dependent. Keep the real (unredacted) copy only on disk when you are about to
   import; never echo it back.
2. **Normalize each entry before import.** Older installs spell the endpoint
   `api:`; the current schema reads `base_url:`/`url:`. Rewrite `api:` → `base_url`
   per entry. `api_mode`, `default_model`, and the `models:` map pass through
   unchanged.
3. **Import via `hermes config set`, not by editing the file.**
   `hermes config set providers.<key> '<entry-as-json>'`. Re-running the same key
   overwrites cleanly, so this is idempotent. Verify with `hermes config get providers`
   and `hermes config check`.
4. **A dotted provider key is split by the config-path parser — rename it.**
   `hermes config set providers.bedrock-mantle.us-east-2.api.aws ...` writes nested
   keys `bedrock-mantle.us-east-2.api.aws` instead of one provider named that, and
   the provider never resolves. Use an underscore/compact id
   (`bedrock_mantle_aws`) and keep the human label in the entry's `name:` field.
   Spot this by reading back `hermes config get providers` and checking every key
   is flat, not nested.
5. **Probe every provider's reachability before reporting success.** An import that
   lands a valid key at a dead endpoint is still broken. Hit `<base_url>/models`
   with the key and record HTTP + timing per provider:
   ```bash
   curl -s -o /dev/null -w '%{http_code}|%{time_total}' \
     "$BASE/models" -H "Authorization: Bearer $KEY" --max-time 8
   ```
   Report reachable vs unreachable per provider, and say plainly that a key is
   valid-but-endpoint-down rather than implying the import failed. An endpoint
   answering 404 on `/models` is still alive (it just doesn't expose that route).

Whole-install round trip (reference)

```bash
# Source
hermes backup                       # -> ~/hermes-backup-<timestamp>.zip
scp ~/hermes-backup-*.zip newmachine:~/   # or rsync over the tunnel
# Target
hermes import ~/hermes-backup-<timestamp>.zip
hermes setup
```
