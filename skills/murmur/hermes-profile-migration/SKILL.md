---
name: hermes-profile-migration
description: Use when moving a Hermes profile between hosts.
license: MIT
author: Venix Agent
version: 1.0.0
category: (root)
---

<!-- provenance: hermes-oro:hermes-profile-migration sha256:4179d01484d23cf9; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Moving a Hermes profile between hosts

## When to Use

- An agent/profile has to move to another machine, or several installs are being
  consolidated onto one box.
- Rebuilding an install on a different OS from an existing home directory.
- Any request of the form "move <agent> over here" — including when the source is still
  actively serving a bot.
- Decommissioning the machine a profile came from: archiving the rest of its home, deciding what
  is regenerable, and leaving the irreversible delete to the owner.

## The shape of it

**It is never a move. It is stage → verify → build → prove → cut over**, with the source
serving until the target answers. Every phase is separately verifiable and separately
reversible; the last one is the only one that touches production, and it is the only one
that needs its own go-ahead.

### 0. Inventory before you copy a byte

```bash
ssh <source> 'cd <home> && du -sh . && du -sh */ | sort -rh | head -25; \
  ls profiles 2>/dev/null; find skills -name SKILL.md | wc -l; ls sessions | wc -l'
```

Sort the tree into three buckets and say which is which in the report:

| Bucket | Examples | Default action |
|---|---|---|
| **State core** | `config.yaml`, `SOUL.md`, `.env`, `auth.json`, `profile.yaml`, `memories/`, `sessions/`, `skills/`, `cron/`, `plugins/`, `pins/`, `*.db` | migrate |
| **Job data** | `work/`, `workflows/`, `workspaces/`, `release-candidates/`, `permission-audit/` | **owner's call** — copy or leave as a server archive; never silently drop, never silently drag gigabytes across on your own initiative |
| **Regenerable / host-specific** | `cache/`, `node/`, `installs/`, `lsp/`, `logs/`, `bin/`, `backups/`, `*_cache.json` | exclude — they are per-machine and re-creatable |

Expect a big gap: on one install the whole home was 15 GB while the state core was under
400 MB. Measure both numbers before proposing a transfer.

### 1. Stage the state core (non-destructive)

A profile-ready copy needs no `rsync`; an ssh+tar stream is enough and keeps owner/group
out of the target's way:

```bash
DEST=<staging dir>; mkdir -p "$DEST"
ssh <source> 'cd <home> && L=""; for p in config.yaml SOUL.md auth.json profile.yaml \
    memories sessions skills cron plugins pins scripts profiles .env; do \
    [ -e "$p" ] && L="$L $p"; done; tar czf - --exclude="profiles/<self>" $L' \
  | tar xzf - -C "$DEST"
```

Two details that matter: build the path list from `[ -e ]` so one absent file cannot abort
the archive, and exclude the profile that is already running on the target so you do not
copy a live agent over itself.

Verify with **hashes of a few load-bearing files plus counts**, not a narrative:

```bash
for f in config.yaml SOUL.md .env; do
  a=$(sha256sum < "$DEST/$f" | awk '{print $1}')       # stdin form: no filename, no escaping
  b=$(ssh <source> "sha256sum < <home>/$f | awk '{print \$1}'")
  [ "$a" = "$b" ] && echo "$f MATCH" || echo "$f MISMATCH $a $b"
done
find "$DEST/skills" -name SKILL.md | wc -l   # expect the source's root count
ls "$DEST/sessions" | wc -l
```

### 2. Build the target profile

`hermes profile create <name>` — and **without `--clone`**, so no bot tokens are inherited.
Then overlay the staged state over the scaffold (replace directories, do not copy into
them), and keep the scaffold's own skills parked rather than deleted.

**Then make the profile inert before the scheduler can see it.** Overlaying `cron/` arms
the imported jobs: with `cron.catch_up_missed: true` the scheduler fires a catch-up burst
for every missed occurrence the moment the profile becomes visible — jobs that deliver to a
platform fail loudly, and jobs that run scripts execute on the wrong host. Neutralise it as
part of the overlay, not after it:

```bash
rm -f profiles/<name>/cron/jobs.json     # keep the staged copy: that is the restore source
hermes -p <name> cron list               # expect: No scheduled jobs in profile '<name>'
```

If the profile is already live, remove by id — `hermes -p <name> cron remove <id>` for each
job — and re-verify the list is empty. A `[paused]` marker is **not** evidence of inertness:
paused jobs still showed armed `next run` times and had already executed.

Two measured facts to carry into the report:

- `hermes profile show <name>` reports **fewer skills than exist as files**. That is
  usually not drift and not loss: **the loader skips dot-directories**, so a retired-skill
  `.archive/` accounts for the gap exactly (321 files − 62 archived = the 259 the loader
  reports). Prove the arithmetic before reporting a discrepancy — count files, count files
  under dot-dirs, and check the remainder equals the loader's number:
  ```bash
  find skills -name SKILL.md | wc -l                                  # total
  find skills -path '*/.archive/*' -name SKILL.md | wc -l              # skipped
  find skills -name SKILL.md -not -path '*/.*/*' | wc -l               # expect the loader's count
  ```
  Any remainder that does *not* match is a real finding. Do not claim "all of its skills
  work" off the file count, and do not claim the difference is benign without the arithmetic.
- The scaffold directory is a real install: after overlay, prove the profile with a one-shot
  turn — `hermes -p <name> -z "Reply with exactly: <TOKEN>"` — which exercises profile
  resolution, config parsing and provider auth in one call.

### 3. De-host the config

A migrated `config.yaml` carries the source OS's absolute paths, and only a few of them
matter — usually the MCP server blocks (`command`, `args`, `PYTHONPATH`, audit/log paths,
upload and state roots) plus any venv interpreter. Do it as **counted substitutions with
assertions**, then read the block back:

```python
for old, new in subs:
    assert src.count(old) == 1, old     # a silent 0 leaves a Linux path in a Windows config
    src = src.replace(old, new)
```

The `patch` tool refuses Hermes config files by design — use a scripted edit plus a
read-back, or `hermes config set` for single keys.

### 3b. De-host memories and skill bodies, not just config

Config is the easy half. `MEMORY.md`, `USER.md`, and skill prose also carry the source
host's facts, and they are **more dangerous** because they read as authoritative and are
injected into every turn. A migrated memory that says "profile runs on Windows" or "service
X is live on `C:\…`" makes the agent confidently wrong in a way no gate catches.

Classify every memory block before merging it into another profile or trusting it:

| Shape | Example | Action |
|---|---|---|
| **Host-scoped** | `C:\…` / `G:\…` paths, `PowerShell`, SAC, `ssh tunnel`, a specific machine's directory layout | keep only if that host is still reachable from the target; otherwise drop |
| **Durable** | doctrine, secrets-handling rules, alert format, verify-don't-assume maxims, repo boundaries | carry across verbatim |
| **Already owned by a skill** | host maps, service ports, project paths | delete the memory line, leave a one-line skill pointer |
| **Rotted state claim** | "service X is live", "`gh` is installed on host Y", "gateway is running" | re-verify before carrying; a liveness claim in memory is a snapshot, not a fact |

Two checks that catch nearly all of it, both cheap:

```bash
grep -nE 'C:\\\\|C:/|Windows|PowerShell|G:\\\\.' memories/MEMORY.md memories/USER.md
grep -c $'\r' memories/MEMORY.md memories/USER.md    # CRLF survives a Windows→Linux copy
```

Then verify each surviving claim against the live host rather than trusting the text —
especially routing and capability claims. A memory saying a tool works on a host, or a
service is up, is exactly the class of statement that was true when written and is now
false. Correct the claim in the **skill that owns that fact**, not by appending a
contradiction to memory.

**Do not merge another profile's memories wholesale.** Most of what a bot profile records
is that host's operational detail; importing it makes the target assert things about
machines it cannot reach. Merge the durable rules, drop the host-scoped detail, and say in
the report which blocks were dropped and why.

### 4. Credentials: split by KEY NAME, never print values

`.env` is the risky half of the migration. Partition it by name — `grep -oE '^[A-Za-z0-9_]+='`
to list names, `grep -vE '^(DISCORD|TELEGRAM|SLACK|HERMES_DISCORD|AGENT_ZERO)[A-Z_]*='` to
withhold messaging credentials — and import only the provider/panel/service keys the
profile needs to run.

**Withhold every messaging token until cutover.** Two hosts holding one bot token both
answer: Hermes' own profile creation refuses `--clone-channels` from a source served by a
live multiplexed gateway for exactly this reason. An inert profile that cannot answer on
any platform yet is the correct intermediate state — say so explicitly instead of implying
the bot has moved.

State where the full staged `.env` and `auth.json` sit, that they are a **second copy of
live credentials**, and that they are deleted or moved at cutover.

### 5. Cut over (owner-authorized, separate step)

Order is not negotiable: **prove the target's platform identity answers on the new host,
then stop the source.** Never the reverse — stopping first buys an outage with no
fallback. Keep the source install intact as rollback, and record the exact moment in the
report along with what was stopped.

## Decommissioning the source host (whole-tree archive)

Moving the profile is half the job when the source machine is going away. The other half is
deciding what else on that host is irreplaceable, and proving you kept it.

### Preserve version-controlled work by pushing it, not by copying it

A repo tree is the one thing whose preservation should cost kilobytes instead of gigabytes.
Sweep every repo for unpushed commits and dirty files, land them as explicit refs on origin (a
recovery branch for uncommitted work, one for unpushed commits), then **verify on the remote**
rather than trusting the push:

```bash
git ls-remote --heads origin      # the new ref must be listed
```

An archive copy of a working tree is worth less than a branch — no lineage, and it is exactly
what a future session fails to find. Re-check every repo for a clean status afterwards, so
"nothing left behind" is a measurement and not a hope.

### Publish a manifest, not a log

The deliverable for a whole-host archive is a manifest that lets the owner decide, in three
tables:

1. **Verified identical** — item, file count, bytes.
2. **Copied with an explained difference** — item, source vs destination, and the exclusion that
   accounts for the delta.
3. **Deliberately not archived** — what, why, and **the way back**: which host or cloud holds
   another copy, or how it regenerates, plus a size or byte count that makes that claim checkable
   later.

Keep it beside the archive with the raw pass logs. A log proves commands ran; a manifest with a
way-back column is what makes a deletion defensible.

### Bulk data has an owner-approved destination, and it is usually not this machine

Settle where gigabytes are going **before** moving them: large low-traffic archives belong on a
server/VPS, and artifacts the owner may need to hand to someone else — world backups, release
bundles — belong in cloud storage where the link is shareable. The workstation keeps state,
tooling and small projects. A "safe" local copy is a real cost on the machine the owner is
trying to free up, so propose the destination and record the answer rather than defaulting to
local disk.

### The irreversible step is a separate, owner-gated action

Stop at the reversible gate: shut the source down, verify the archive, then report the
reclaimable size with the exact command for the owner to run. Deleting a disk image,
unregistering a distro, or removing the source home is authorized separately, and only once the
manifest has been read.

## Pitfalls

- **`cp -r src dst` nests when `dst` already exists** — you get `dst/src/...`. A recursive
  `find | wc -l` still "matches", so the count check will not catch it: assert the depth
  (`[ -d "$dst/src" ] && echo NESTED`) or copy contents with `src/.`.
- **A hash comparison can report MISMATCH on identical digests** (coreutils escapes a line
  when the filename contains a backslash). Compare the stdin form `sha256sum < file`.
- **GNU `cp -a` onto a Windows/DrvFs mount fights ownership** — prefer `cp -r` and verify counts.
- **`hermes config set` cannot store a digits-only identifier as a string**: YAML parses it
  as an integer and the consumer rejects the payload; quoting it stores the quote
  characters. Use an environment variable for such values, and note that a migrated data
  store may be *scoped* by that identifier — see `hyatlas-memory-setup` for the symptom
  (structurally healthy store, zero search hits).
- **Do not copy the source's own nested `profiles/` into a profile home**, and check for
  name collisions with profiles that already exist on the target.
- **Do not copy caches, venvs, `node/` or `installs/`** — host-specific, large, and can
  break the target install.
- **A copied profile is not inert.** `cron.catch_up_missed: true` fires the imported jobs
  the first time the profile is visible to the scheduler, so neutralise `cron/jobs.json`
  *before* the overlay completes — never after. Watcher scripts written for the source OS
  are usually harmless no-ops on the target, but their deliveries are real attempts, and a
  `[paused]` display is not evidence they did not run. Check `cron/executions.db` for
  timestamps *after* the profile was created, not just the job list's status column.
- **Withholding messaging tokens makes the bots inert; it does not make the profile
  inert.** Cron, hooks and MCP servers are separate execution paths that a missing Discord
  token does not disable. Enumerate what the imported tree can start on its own before
  calling any of it inert.
- **A staged copy is not a clean handover.** The owner should be told what is staged, what
  is deferred, and where the credential-bearing files are.

## Verification gates (in order)

1. Staged sha256s match for config, SOUL, `.env`; skill and session counts match.
2. `hermes profile show <name>` resolves the path, model and skill count.
3. Config reads back with target-OS paths (`hermes -p <name> config get mcp_servers.<x>.command`).
4. One-shot turn returns the expected token.
5. Zero messaging tokens present in the live profile until the owner calls cutover.
6. Source units still active throughout phases 0–4.

## Rollback

Source untouched and serving; staging tree retained; the new profile is a directory plus a
scheduled task/service entry, so rollback is "delete the profile, stop the task" — state
it that plainly in the handover.
