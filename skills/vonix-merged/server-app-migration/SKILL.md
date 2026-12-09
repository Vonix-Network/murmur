---
name: server-app-migration
description: Move a self-hosted app between servers safely.
license: MIT
author: Hermes Agent
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/server-app-migration sha256:69ff3a88d9cee8a0; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Server App Migration

Moving a self-hosted application between machines: pull the source from the old
host, clean it, and prove it installs from scratch on the new host. This covers
both halves the user usually wants in one request — **the code** and **the data**
— and the failure modes that only appear on a *fresh* install.

Delegate to the app's own language toolchain for build specifics; this skill
govens the transfer, the secret boundary, and the fresh-install verification.

## When to Use

- "Migrate my app / agent / site to the new server."
- "I'm switching machines — move my projects across."
- "Build it so it's ready to install on a fresh host."
- Any request to copy source or data between hosts, or to verify an app installs
  from scratch.

## Step 0 — Confirm the target before touching anything

Decide these up front, because they change every later step: **direction** (push
vs pull), **scope** (which projects, and whether data is included), **where the
build lands** (build locally for a later install vs deploy straight to prod), and
**whether the destination can carry the source's load**.

If the user says "migrate," ask which of those is unclear rather than
guessing — do not start transferring on an assumed target.

### Size the destination against the source's MEASURED load, not its disk

A destination chosen for disk space alone is the most expensive mistake in this
class of work: everything installs, verifies, and then falls over under real
traffic. Measure both sides before committing to a plan — this is a read-only
pass and it takes minutes.

**Do not mistake abundant storage for a capacity blocker.** A target with ample
free disk can safely receive large, non-regenerable roots, dumps, and image
archives without compressing or pruning them merely to save space. Disk headroom
solves the storage question only; CPU, RAM, swap, database floors, and runtime
parity still decide whether the estate fits. Report those constraints separately
and prefer integrity-preserving, resumable transfers over storage-saving shortcuts.

**Source — actual load, not provisioned capacity:**

```bash
# Memory truth: MemAvailable is the number, MemFree is not.
awk '/^MemTotal|^MemAvailable/{printf "%-14s %8.2f GB\n", $1, $2/1048576}' /proc/meminfo
uptime; nproc; swapon --show
cat /proc/pressure/memory
# Per-service resident cost, unit by unit:
for u in <custom units>; do p=$(systemctl show "$u" -p MainPID --value 2>/dev/null)
  [ -n "$p" ] && [ "$p" != 0 ] && awk -v u="$u" '/VmRSS/{printf "%-34s %6d MB\n", u, $2/1024}' "/proc/$p/status"
done
```

- The per-service RSS **sum** is an upper bound — it overcounts shared pages.
  The authoritative figure is `MemTotal - MemAvailable`. Report both, labelled.
- A source running at zero swap with real load has no headroom, so the
  destination must be at least as large — not "close enough".
- Destination: `nproc`, `MemTotal`, `df -h /`. **RAM is the binding constraint**
  and is routinely the smallest number in a VPS quote; a box is sold on disk and
  CPU share, and an order-of-magnitude disk figure says nothing about memory.

**State the verdict before doing any work.** "The app fits, the estate does not"
is a valid and common outcome: an app server (proxy + database + one app process)
may fit in ~1.5–2 GB while the *rest* of the estate — agent runtimes, dashboards,
preview servers, a second database engine, agent state — needs many times more.
When the destination cannot carry the whole source, say so and put the scoping
options in front of the owner (resize the target, migrate a named subset, or
split across hosts). Do not begin staging on an under-resourced target and
discover the ceiling after data has moved.

### Reconcile documented, staged, and live state

A migration status is a set of separate gates, not one boolean. Before reporting
it, read source and destination independently:

```bash
ssh <source> 'hostname; date -Is; free -h; df -hT /; systemctl --type=service --state=running --no-pager; ss -tlnpH'
ssh <target> 'hostname; date -Is; free -h; df -hT /; systemctl --type=service --state=running --no-pager; ss -tlnpH'
```

Report disk capacity, compute headroom, service parity, application health, data
parity, transport completion, cloud-sync state, and cutover state separately.
A staged tree, manifest, status document, or service-active result is not live
acceptance. When a state document disagrees with the target's running services,
listeners, database, or per-host responses, label the document stale and use the
fresh live read-back; do not merge the two narratives into a false completion
claim. A healthy core app or matching selected row counts proves only that
scoped property, not full-estate migration.

## A2A is the wrong tool for a one-time move

When asked to "migrate between servers," do not reach for agent-to-agent (A2A)
transfer. A2A needs the old host running a reachable endpoint with credentials and
is built for live agent dialogue, not bulk data. The supported path is
**`hermes backup` on the old machine → move the archive → `hermes import` on the
new one** (for a Hermes install), or **rsync/SSH of the project tree** (for any
other app). Say this up front rather than improvising an agent bridge.

## Step 1 — Establish SSH access (push a public key, never a private one)

Generate the key ON the destination machine and install only the public half:

```bash
ssh-keygen -t ed25519 -N "" -C "<user>@<host>" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub          # this is the only half that leaves the box
ssh-copy-id -p <port> <user>@<host>   # or append .pub to ~/.ssh/authorized_keys
ssh -o BatchMode=yes <user>@<host> 'hostname; whoami'   # verify key-only login
```

- **Never print, copy, or transmit the private key.** Print the `.pub` and its
  fingerprint only.
- Create/modify the destination key on the machine that will *use* it. In WSL,
  that is the WSL key, not the Windows OpenSSH key — do not mix the two.
- `BatchMode=yes` makes a failed key auth fail fast instead of prompting, so a
  scripted check is unambiguous.

## Step 2 — Recon before pulling anything (measure, then scope)

Do not pull "everything." Inventory the source first and get the user to scope it:

```bash
ssh <user>@<host> 'df -h /; ls -la ~; du -sh ~/*/ | sort -h | tail -30'
ssh <user>@<host> 'find ~ -maxdepth 4 -name .git -type d'   # git repos migrate by clone, not copy
```

- **A near-full source disk (e.g. 99%) means no archives on the source side.**
  Stream with `rsync`/`sftp`; never plan to `tar` on the old host.
- **Git repos with a reachable remote migrate by `git clone` on the new host** —
  only uncommitted work and non-git artifacts need transferring. Check remotes
  before assuming a raw copy is needed.
- **Private repos need the authenticated clone the source host already has** —
  if anonymous `git clone` fails with `could not read Username for 'https://github.com'`,
  pull the working tree over SSH instead of fighting auth. Do not ask for a token.
- Split findings into buckets (active source / build artifacts / re-clonable
  clones / agent state) and let the user name the keepers before transferring.

## Step 2b — Prefer pushing built artifacts over building on the destination

Standing owner preference for this class: **transfer built artifacts and copy the
deployed tree; do not install toolchains and rebuild on the destination.** It
keeps the target's storage clean and optimal, and it removes a whole class of
"works on my build host" divergence.

1. **Inventory which trees are actually rebuildable before assuming any are.**
   Resolve each service's deployed tree and test for a git remote:

   ```bash
   for d in <deploy trees>; do
     printf '%-40s ' "$(basename "$d")"
     if [ -d "$d/.git" ]; then
       printf 'remote=%s branch=%s\n' \
         "$(git -C "$d" remote get-url origin 2>/dev/null || echo NONE)" \
         "$(git -C "$d" rev-parse --abbrev-ref HEAD 2>/dev/null)"
     else printf 'NO_GIT\n'; fi
   done
   ```

2. **A no-remote tree is an artifact, not a build.** Deployed services are often
   never committed anywhere. Those cannot be rebuilt at all — they are copied
   verbatim, and until they are copied they are a **single point of loss on the
   source host**. Report them as such; this is usually the highest-value finding
   of the recon pass, and the owner will want to hear it before the transfer.
3. **Check whether the artifact is already host-neutral.** A self-contained
   release (a statically-ish linked binary, a framework's standalone server dir,
   a built SPA) runs as-is — copy it, do not rebuild. Confirm with `file` and by
   checking for bundled dependencies rather than guessing from the directory name.
4. **Never copy build caches.** Exclude browser runtimes, module caches,
   package-manager stores, and tooling AppImages explicitly. They are regenerable
   and frequently the largest directories present, so leaving them in a `du`
   total badly overstates the real transfer set and bloats the destination.
5. **Two things cannot be pushed and are their own step:** a live **database**
   (dump/restore — never a file copy of a running datastore, and never report its
   data directory size as if it were a transferable artifact) and an artifact
   compiled for a **different architecture**. Name both in the plan up front
   rather than letting them surface mid-transfer.

## Step 3 — Secret-safe transfer (the exclusion list is mandatory)

An rsync of an app tree WILL carry production secrets unless excluded. Build the
list from the app's own policy (its `AGENTS.md`/`.gitignore`/`.env.example` name
the protected paths), and after every transfer **scan for what slipped through**:

```bash
rsync -az --delete \
  --exclude 'node_modules/' --exclude '.git/' \
  --exclude '.env' --exclude '*.env' \
  --exclude 'data/config.json' --exclude 'data/*.bak*' \
  --exclude '*user-upload*/' --exclude 'data/logs/' \
  <user>@<host>:/path/to/app/ ./app/

# verify: any secret-bearing file that still arrived
find . -type f \( -name '*.env' -o -name '*.pem' -o -name '*.key' -o -name 'config.json' \)
```

- `--delete` plus an `--exclude` does NOT remove a file that a *previous* run
  already brought over — check and quarantine explicitly.
- **If prod secrets land on the new box, quarantine them immediately and do not
  echo their values** (you may read structure, never secret values). Then re-scan.
- **Live user data (uploads, attachments, DB dumps) is data migration, not
  source.** Keep it out of the working tree and track it as a separate data step.
- Use locally generated throwaway values for any secret needed to boot the app
  (`node -e 'console.log(require("crypto").randomBytes(48).toString("hex"))'`),
  in a gitignored dev env file. Never the production values.

## Step 4 — Prove the FRESH install works (the part that hides bugs)

A running production server proves nothing about a fresh install. Migrations and
seed steps on a live DB ran *incrementally* over time; replaying them against an
empty DB exercises code paths that never ran in production. Expect fresh-install
failures to be real bugs, not environment problems.

Boot the app against a clean DB and follow it to a completed first-run setup.
When a migration blows up, do not fix one failure per boot cycle — enumerate the
whole set at once; see `references/migration-portability-probe.md`.

Common fresh-install defect classes (all seen in the wild):

- **Non-idempotent migrations.** `schema.sql` already defines a column that an
  early migration re-adds via `ALTER TABLE ... ADD COLUMN`; on a fresh DB the
  re-add throws `duplicate column`. The runner must swallow "already exists"/
  "duplicate column" per statement — a header comment *claiming* it does is not
  proof it does.
- **Dialect-specific SQL silently shared.** Migrations written for Postgres
  (`JSONB`, `TIMESTAMPTZ`, `BIGSERIAL`, `TEXT[]`, `CREATE EXTENSION`, GIN/
  `to_tsvector`, `DROP TABLE ... CASCADE`, `::` casts) fail on SQLite. If the
  app advertises a SQLite dev path, verify it actually reaches the newest
  migration.
- **Guarded syntax rewritten away.** A runner that rewrites `ADD COLUMN IF NOT
  EXISTS` → `ADD COLUMN` for SQLite *removes* the guard; without a matching
  try/catch the migration then dies.

## Step 5 — Plan the data migration explicitly

Code and data are separate deliverables. Before promising a migration, establish:

1. **Live engine + database name** (`SELECT version()`, or the service env).
2. **The app's own migration runner** creates the target schema (do not hand-write
   DDL) — then load data into it.
3. **A dump/restore path** (`pg_dump`/`pg_restore`, or an app-provided idempotent
   copy script) and the exact ordering: schema → data → seed → verify.
4. **Row-count verification per table** (users, linked accounts, balances/history,
   social graph) — a migration is not done until counts match both sides.
5. **Call out irreversible steps** (dropping tables, fusing datastores) and require
   explicit authorization before them.

Honor any project boundary doc (e.g. `PROJECT-BOUNDARIES.md`): "one deployable"
is not the same as "one fused data model." Consolidating deployment is safe;
merging separate datastores is a decision that needs the owner's sign-off.

### Accepting accounts is an auth-parity gate, not a row copy

Migrated users must be able to sign in on day one with the password they already
have. That fails on **semantics**, not on hashes — so read the upstream login
implementation before writing the import.

- **Reproduce the old account-resolution predicate.** A legacy site resolving
  `WHERE LOWER(username)=LOWER(?) OR LOWER(email)=LOWER(?)` lets users sign in
  with either identifier. An import matching `username` only returns
  `invalid_credentials` for everyone who habitually types their email — correct
  password, intact account, and it still reads as a broken migration.
- **Derive the validator from the live rows, not from taste.** Real data contains
  spaces, trailing periods, and full email addresses as usernames; an alnum-only
  rule silently drops them and locks people out. Reject control characters and
  bound length; allow the rest. Usernames are not a security boundary.
- **Select `role` and carry it through login.** A login constructor defaulting
  `role: "user"` instead of reading the column demotes every administrator
  silently — they authenticate fine, then find no admin panel.
- **Make the import idempotent** and re-run it as the evidence.

### A rebuilt app can add a second place a person must exist

A new social surface (messenger, comments, presence, DMs) usually gets its own
identity/member table separate from the account store. Populating it **lazily** —
write the row when a person first opens that page — is the default mistake: the
directory then contains only people who have already visited. A member who has
never opened it is absent from search and cannot be messaged, which the owner
reports as "X isn't there" and reads as a migration that lost them, even though
the account row is perfect.

- **Seed the feature's identity store from accounts at startup**, idempotently
  (upsert on the account id), skipping banned/suspended accounts. Log the seeded
  count so the next reader can see it happened.
- **Prefer `display_name` with a fallback to `username`.** Legacy rows often carry
  a real display name that differs from the login name, and the owner will search
  for the display name.
- **Verify by search, as a user who has never visited.** Register a throwaway
  account, log in, and query the directory endpoint for a member who has never
  opened the feature. Then delete the throwaway and confirm the account count
  returns to the migrated total.
- Directory listings are usually capped (a `LIMIT` in the query). A paginated
  first page is not proof of completeness — prove reachability with a substring
  search for a specific member rather than counting rows.

A `401` proves only that lookup-or-verify failed; posting a knowingly wrong
password to "confirm" a login bug proves nothing. Register a throwaway account
with a known password and exercise username, email, uppercase email, wrong
password, and a migrated admin's role. Delete it after and confirm the count
returns to the migrated total.

Full procedure — including copying a SQLite store into a live service (the WAL
rewrite leaves the same file size and a different hash) and bulk-exporting rows
over ssh without a tab delimiter collapsing into a silent zero-row import — is in
`references/user-data-and-auth-parity-migration.md`.

### Archive and transport acceptance

For chunked or resumable migrations, keep these gates distinct: packaging,
transport to the destination, provider/cloud synchronization, and acceptance.
Record the expected and present chunk counts, file/byte totals, and exact
manifest or digest for every root. A packer or `tar` write error fails that root
closed; do not accept the preceding chunks as a complete migration. A file path
visible through DriveFS or a mounted provider proves local presence only, not
remote synchronization. Re-run a bounded preflight before resuming and verify
only the failed or missing region; do not blindly replay the whole run or widen
its scope. If the measured target root is materially smaller than the measured
source root, stop acceptance immediately even when the transfer process exits
zero; preserve the scope marker, quarantine or remove only the clearly partial
target artifact, and restart that root with a fresh source/target manifest and a
new resumable boundary.

### Full-estate staging and isolated database restore

For an owner-authorized old-server estate migration, freeze an immutable scope
that names every persistent root, database, Docker volume/image, protected-data
rule, and denied effect. Create a root-only destination staging directory and
transfer large file roots independently so each root has its own source status,
target status, byte count, and resumable retry boundary:

```bash
ssh <target> 'install -d -m 700 -o root -g root /srv/transfer/<run>/{files,db-dumps,docker,manifests}'
ssh <source> "tar --numeric-owner --xattrs --acls --ignore-failed-read -C / -cf - -- <root>" \
  | gzip -1 \
  | ssh <target> "gzip -d | tar --numeric-owner --same-owner --same-permissions --xattrs --acls -xpf - -C /srv/transfer/<run>/files"
```

Log the three pipeline statuses separately. A target exit of zero does not erase
a source `file changed` or read error; record that root as drifted and run a
bounded catch-up pass after the source manifest is re-read. Do not stream the
whole estate as one opaque archive because one late failure would destroy the
retry boundary and hide which root is incomplete.

Dump every PostgreSQL database in custom format and the globals separately; dump
MySQL logically with routines, events, triggers, and transactional consistency;
export named Docker volumes and images by digest instead of copying raw database
or Docker engine directories. Keep protected dumps mode-600/root-owned in the
staging tree. Treat each database engine as its own acceptance lane: a dump
transfer proves transport only. For every database, retain dump identity and
size, isolated-target restore evidence, schema/object inventory, per-table counts
or equivalent row/byte checks, and engine-specific roles, grants, extensions,
routines, events, triggers, large-object, charset, or compatibility checks where
applicable. If one engine has only a transferred dump and no isolated restore and
reconciliation, the full migration remains incomplete. When a database restore
needs the `postgres` service account, do not assume that `pg_restore` can read a
root-only staging path and do not assume that `pg_restore ... -` is accepted as
stdin on the installed version. Use a short-lived postgres-owned scratch
directory, copy one dump into a mode-600 scratch file as root, run `pg_restore` as
`postgres`, and remove the file with a trap after success or failure:

```bash
ssh <target> 'install -d -m 700 -o postgres -g postgres /var/lib/postgresql/.migration-restore'
ssh <target> 'tmp=$(mktemp /var/lib/postgresql/.migration-restore/dump.XXXXXX); \
  trap '\''rm -f "$tmp"'\'' EXIT; \
  cat /srv/transfer/<run>/db-dumps/postgres-<db>.dump > "$tmp"; \
  chown postgres:postgres "$tmp"; chmod 600 "$tmp"; \
  runuser -u postgres -- pg_restore --exit-on-error --no-owner --no-acl \
    --dbname=mig_<run>_<db> "$tmp"'
```

Restore only into isolated names, never into an active target database. Read back
restore exit status, table inventory, exact per-table counts, database size, and
zero scratch residuals. A successful dump transfer is not a successful restore.
For mutable file roots, require source/target metadata-aware manifests plus a
fresh source re-read; if they cannot converge without a maintenance cut point,
report the exact drift instead of accepting a mixed snapshot.

## "Fully standalone?" is a proxy-and-code audit, not a claim about intent

After replacing one service with another, the owner will ask whether the new
thing is independent. Answer it with two greps and one socket check, because the
usual answer is "it looks standalone and isn't".

1. **A blanket catch-all proxy defeats every per-route rule.** One
   `location /api/ { proxy_pass <old-service>; }` means anything the new app does
   not implement silently resolves against the old one. The site then passes every
   smoke test while depending on another process — measured: three endpoints
   (`/api/minecraft/servers`, `/api/features`, `/api/tickets`) still answered from
the retired service months after the registry moved.

   ```bash
   grep -n 'proxy_pass' /etc/nginx/sites-enabled/<site>.conf
   ```

   Enumerate the paths the frontend actually calls (`grep -rhoE '"/api/[a-z0-9/_-]+'
   <client assets> | sort -u`) and confirm each is served by an explicit location
   for the new app. Then delete the catch-all rather than narrowing it: unknown
   paths should return the new app's own 404, so a missing route is visible instead
   of silently resolving against old code.

2. **Dead client code pointed at the old service is a loop waiting to re-arm.** A
   `REGISTRY_URL_DEFAULT` / base-URL constant still naming the previous host is
   harmless only while unreferenced; grep the symbol to prove nothing calls it,
   then delete the function and the constant in the same change. Leaving it is how
   the dependency comes back the next time someone "fixes" the fallback path.
3. **Prove independence from the running process, not the config.** A healthy
   service and a clean config can both coexist with a live dependency:

   ```bash
   PID=$(systemctl show <unit> -p MainPID --value)
   ss -tnp | grep "pid=$PID," | grep ':3199' && echo DEPENDS || echo INDEPENDENT
   systemctl show <unit> -p Environment --value | tr ' ' '\n'   # no old-host URL
   ```

   Then walk the whole user journey (register → login → session → each data
   surface) and confirm no step touches the old service.

**Report the boundary, not the word.** A site can be standalone while the fleet is
not, and the honest answer names both. Six subdomains still served by the old
service used one retained path — an OIDC discovery document plus `/oauth/` — to
sign users in. Cutting it to make "standalone" literally true would have broken
SSO across every one of them. Keep the shared SSO surface, state exactly which
paths are retained and why, and offer the full move as a separate scoped project
with its own authority. "Yes, except SSO for six other subdomains — here is what
that costs to close" is the answer that survives review; a bare "yes" is not.

## Step 6 — Gate the cutover on the real DNS blast radius

A migration is not "point the domain at the new box." Before proposing any DNS
change, establish exactly which hostnames move and what each currently serves.

1. **Test for a wildcard record — do not assume the named hosts are the whole
   surface.** Query a hostname that certainly does not exist:

   ```bash
   getent ahostsv4 "zzqtest-nonce-$(date +%s).<domain>" | head -1
   ```

   A resolved address means a `*.<domain>` record is live, so **every** subdomain
   under that zone already has a destination. The set that moves is "everything
   anyone has ever created", not the handful in the vhost configs.
2. **Enumerate every hostname served and the backend behind it.** Read
   `server_name`, `root`, and `proxy_pass` per vhost and match upstream ports to
   listening processes:

   ```bash
   for f in /etc/nginx/sites-available/*; do \
     grep -hoE 'server_name [^;]+|proxy_pass [^;]+|^[[:space:]]*root [^;]+' "$f"; done | sort -u
   ss -tlnpH | awk '{print $4, $6}'
   ```

   Subdomains proxying to their **own** port or container are exactly what a
   wildcard move breaks — they have no counterpart on a destination that only
   runs the main app.
3. **Check what the destination does with an UNLISTED hostname.** A catch-all
   `server_name _;` marked `default_server` serves app content to every hostname,
   so unmigrated subdomains return the *wrong site* rather than an error. Verify
   per-host **content**, never the status code: a `default_server` answers `200`
   for anything. Probe with distinct `Host:` headers and compare titles/bodies.
4. **Never move a wildcard to a destination that cannot serve its members.**
   Recommend a **named-record cutover**: switch only the specific hostnames whose
   backends exist on the destination, and leave the wildcard pointed at the
   source until the remainder is migrated. State this as the plan, explicitly,
   because "point the wildcard at the new box" is the intuitive-and-wrong move.
5. **TLS is part of the gate.** The destination certificate must be trusted by
   whatever CDN/proxy sits in front of it, and an apex cert must actually cover
   the API hostname — an origin-served landing page in answer to API calls breaks
   every existing client even when the page returns 200. A self-signed origin
   cert under a strict full-validation proxy yields a hard error for every host;
   issue a real cert, often via DNS-01 while the records still point at the
   source and HTTP-01 cannot validate.

## Migrating an agent install's custom tooling

When the thing being "moved" is a Hermes (or similar agent) install, the custom
tooling — MCP servers, plugins, custom skills — is a migration scope of its own and
lives in three places, none of which `hermes backup` alone makes install-ready on a
*different* interpreter/host:

1. **Declared MCP servers** — parse `config.yaml` `mcp_servers` (don't eyeball);
   the server *code* is usually outside the Hermes home (`/opt/<name>-mcp/`), found
   via the `args:` path, with its own venv.
2. **Plugins** — `~/.hermes/plugins/*/plugin.yaml` (name/version/kind).
3. **Profiles** — each `~/.hermes/profiles/*/config.yaml` has its OWN `mcp_servers`
   and plugin list; the default profile is not the whole inventory.

For each self-authored MCP server, derive its setup contract from its own code
(env-var names via grep, the `__main__` required-vars guard, auth scheme) and
reproduce the venv from its `requirements.txt`. Copy `${VAR}` secret *references*,
never literal values. The worked pattern (three greps that recover a server's full
setup contract, instance-per-target registrations, venv repro) is in the
`hermes-agent` skill, under its migration references.

**The secret boundary on "copy the auth":** do not read secret values out of a
source `.env` into a transcript. Name which credentials the user must fetch
themselves and where they go; offer to move env-store entries + key files over a
tunnel WITHOUT printing values as an explicit, owner-authorized action — never
silently.

## Working style for this class

- **Recon and measure before acting**; present bucketed findings and let the user
  scope. Do not silently drag tens of GB.
- **Report the honest state of the codebase**, including blockers, rather than
  papering over them — a discovered fresh-install bug is a finding to surface, not
  to hide.
- **Keep prod secrets out of the transcript at all times**; that rule survives the
  whole migration.
- Prefer user-local installs (nvm, static binaries) when there is no sudo.

## References

- `references/postgres-schema-and-data-migration.md` — splitting a schema into its
own database: generating DDL from `pg_dump` without losing the constraints, the
foreign-key **cycle** that makes any ordered load impossible (deferrable constraints
in one transaction), the root-owned work dir that makes every `\copy` silently load
zero rows, sequence realignment, and verifying without trusting the migration's own
report.
- `references/user-data-and-auth-parity-migration.md` — the acceptance lane for
  migrated accounts: reading the upstream login predicate (username **or**
  email), deriving a validator from live rows, carrying `role` through login,
  testing with a credential you control, copying a SQLite store into a running
  service (WAL rewrite gives same size, different hash), and bulk-exporting rows
  over ssh without a collapsing tab delimiter.
- `references/migration-portability-probe.md` — the all-at-once probe that
  enumerates every migration that fails on a given engine, plus the runner fixes.
- `references/estate-inventory-and-capacity-sizing.md` — the read-only recon pass
  for a full-server migration: per-service resource attribution, nginx/systemd/
  Docker estate enumeration, unversioned-tree discovery, transfer-set sizing, and
  the owner-facing report shape.
