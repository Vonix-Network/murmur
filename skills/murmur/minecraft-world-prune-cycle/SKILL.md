---
name: minecraft-world-prune-cycle
description: Prune a Minecraft world by InhabitedTime and deploy it.
license: MIT
author: Hermes Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/minecraft-world-prune-cycle sha256:dbfc93d0b65a05d6; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: content, platforms -->
# Minecraft World Prune Cycle (InhabitedTime / MCASelector)

Recurring, verified pipeline for trimming unexplored Minecraft terrain and
deploying the result. Vonix runs this weekly (Fridays 00:00 local) for
**Isle of Berk** (`a0b7f085`, Forge 1.18.2).

## When to Use

- "prune the world", "trim chunks", "weekly world maintenance"
- Any InhabitedTime / MCASelector delete request for a Pterodactyl server
- Deploying a trimmed world archive and verifying the resulting boot

## Pipeline

1. Keep the panel archive immutable; all work happens on a copy.
2. Download the archive; validate size byte-for-byte.
3. `tar -tzf` full read (never pipe to a truncating reader — exit 141 is not
   validation; a full pass must run to completion and report its own exit code).
4. Extract ONLY `world/`.
5. Enumerate every dimension root that has a `region/` dir.
6. MCASelector `--mode delete --query 'InhabitedTime < "15 minutes"'` per dimension.
7. Verify present chunks via Anvil location headers + chunk NBT.
8. Delete zero-byte region husks (see pitfalls).
9. Package new `.tar.gz` + fresh SHA-256 sidecar.
10. Upload over SFTP, delete old `/world`, decompress, verify.
11. Start, confirm `Done (...)!` in `logs/latest.log`, then announce.

A scheduled, fully unattended cycle additionally needs, in order: a player-facing
countdown and `save-all` before any disruptive step; a confirmed `offline` state
(Pterodactyl stop is asynchronous — poll until it lands); and its own archive
rotation. See "Archive rotation" below.

`15 minutes == 18000 ticks`.

## Pitfalls that cost real time

### SFTP `get <file> /dev/stdout` does NOT stream file bytes
It writes SFTP protocol output, so `tar` sees `not in gzip format`. Use
`sftp get <remote> <local>` then extract, or `reget` to resume a partial file.

### Heap must fit the box AND the Hermes cgroup, not the world
`-Xmx6G` on a 7.4 GiB host got java OOM-killed mid-run
(`oom-kill: constraint=CONSTRAINT_MEMCG`). Check `free -h` first. Use `-Xmx2G`.
A killed run leaves earlier dimensions done; resume with the remaining ones only.

### `pgrep -f <script>` matches your own watcher and shell
A watcher whose command string contains the script name makes the script look
alive after it died. Match the exact invocation
(`pgrep -f 'bash /abs/path/script.sh'`) and confirm the java PID exists.

### A panel helper that pipes its own output reports success while returning nothing
Wrapping a `curl … | sed | tail` helper in a function, then piping that function
into another reader, dies with `exit 141` (SIGPIPE) and hands the reader an empty
string — which reads as "no data" and sends you debugging the wrong layer.
Capture the helper to a variable or a `mktemp` file first, then feed that to the
parser. Same family as the `tar -tzf | head` trap above: a truncating reader on a
pipeline is not a result.

### Do not conclude "the code is broken" from an empty result on live state
When a query over live panel state returns nothing, the data may simply have
changed underneath you. An archive-discovery helper that "matched nothing" looked
like a shell-quoting bug and survived three separate fixes to the regex — which
was correct all along — because the file it was searching for had already been
deleted from the node. Before editing a selector, confirm the thing being selected
still exists (`files/list` and read the entries yourself). An empty match against a
mutating remote is a data question first, a code question second.

### MCASelector leaves zero-byte region husks
After a delete pass most overworld region files become 0 bytes and contain no
chunks. They inflate file counts and the archive. Remove only
`*/region/*.mca` with `size == 0` (poi/ and entities/ are not affected) and
re-verify that present-chunk counts are IDENTICAL.

### Verify real chunks, not selection output
Selection CSVs can include empty/deleted slots. Read the Anvil location header,
then the chunk NBT `InhabitedTime`. **Tag-name length must be read, not
hardcoded**: `InhabitedTime` is 13 bytes, and hardcoding a 15-byte length
silently matches nothing and reports a false pass of 0 chunks.

### WSL disk numbers lie
`df` inside WSL reports the VHDX growth ceiling (e.g. 1 TB), not free space on
C:. Use `powershell.exe Get-Volume` for the real figure. VHDX does not shrink
on its own after cleanup.

### Panel file-delete refuses directories
The MCP `delete_server_file` never accepts a directory. For `/world` use the
Client API `POST .../files/delete` with `{"root":"/","files":["world"]}`
(returns 204), or `rename` the dir aside first as a reversal net.

### Extracting the archive on the node has exactly one working route
There is no shell on the game container: the Minecraft console validates commands
server-side, so `POST .../command` with `sh -c "tar -xzf …"` returns **400**. Use
the panel's own decompress endpoint, and send the exact body it wants —
`{"root":"/dir","file":"name.tar.gz"}`, field **`file` singular**. A `files`
array returns `422 The file field is required.` Do **not** reach for
`/files/compress` here: it *creates* an archive and does not extract, so a deploy
that uses it deletes `/world` and produces no world at all.

### `Accept: application/json` is mandatory, and 302 means REJECTED
Without that header the panel bounces the request and returns **302 with an HTML
body**, so a rejected call is indistinguishable from a working one if you only
check for non-2xx. Probe routes with a real header and a real body: with an empty
`{}` body a *working* route can still return 302, which makes route-existence
tests meaningless. Treat `200/201/202/204` as success and `302` as failure; `422`
(with the header present) is the useful diagnostic. Full request/response shapes:
see `the `pterodactyl-files-api.md` reference (unavailable in this tree; do not attempt to load it)` in the `pterodactyl-game-server-ops` skill.

### A 204 from `/files/decompress` is not proof
Re-list and confirm the extracted tree, `level.dat`, and region file counts
before deleting the old world. Read a real file back (`files/contents`) — a
populated directory listing alone does not prove bytes landed.

### `limits.disk == 0` means NO QUOTA, not "unreadable"
Pterodactyl reports `attributes.limits.disk = 0` for an uncapped server, which is
why a bare `0` also shows up in `list_servers`. A pre-flight that treats `0` as a
failed read aborts every run. Branch on it: a positive quota gets exact
arithmetic (upload + decompressed + headroom, crediting back the space `/world`
frees when deleted); a zero quota cannot be arithmetically pre-flighted from the
client API at all, so gate on the artifact's own plausibility instead and say
plainly in the log that the node is uncapped. Do not invent a free-space number.

## Scheduling the cycle unattended

When the owner asks for a recurring timer rather than a manual run, the risk profile
changes: nobody is watching at fire time, so every gate must fail **closed** and the
run must be re-runnable after a partial failure.

**Do not run this long live pipeline through an agent-backed Hermes cron prompt that
invokes the wrapper with a foreground terminal call.** The agent's inactivity watchdog
and the terminal foreground ceiling can kill the wrapper during the player countdown,
leaving a stale phase marker and no terminal report. Use a Hermes `no_agent` cron job
whose script is a small executable wrapper under `$HERMES_HOME/scripts/` that `exec`s
the deterministic pipeline. Set `cron.script_timeout_seconds` above the pipeline's
worst-case bounded stages plus operational margin; this setting is global to no-agent
scripts, so record that scope before changing it. Verify the stored job (`no_agent`,
script filename, schedule, delivery) and timeout by read-back before clearing any
stale phase marker or allowing the next live window.

**No-agent is not no-supervision.** Keep the LLM out of the effect path, but do not
call the workflow fully hardened merely because the scripts contain an `EXIT` trap and
an autonomous recovery stage. In-process traps and parent-owned recovery cover handled
failures; they do not survive `SIGKILL`, host loss, or every stop-request race. If the
requirement includes recovery after process or host death, add an independent,
deterministic watchdog or service supervisor that reads durable phase and point-of-no-
return state. It may restart the unchanged world before deletion or invoke the recorded
rollback after deletion, but must fail closed on unreadable or ambiguous evidence. Use
Use an LLM only for advisory status and reporting, never as the recovery authority. See
`references/supervision-and-recovery.md`.

**Manual takeover is an explicit safety state, not an informal continuation.** If an
owner aborts or takes over a failed live run, first verify that the automated controller
has exited and its lock is gone; preserve the failed phase and reports as evidence; pin
the exact archive by name and expected bytes; and suppress any automatic restart before
continuing manually. Do not clear the phase marker merely to make the next command pass.

**Treat a panel-compress timeout as UNKNOWN, not as proof that no archive exists.** Re-list
the rollback pool and poll until the new archive appears and its size is stable. Before
any large download, cross-check the panel-reported size against an SFTP `ls -l` size,
require two stable panel listings, then require local `stat` to equal that pinned size.
A compressed archive is not expected to equal the uncompressed world-directory size;
archive byte identity and structural validation are the acceptance gates.

- **Read the existing pipeline's state before designing the schedule.** A prior

  manual cycle usually left working stage scripts, run-state notes, and per-stage
  report files. Inventory those first — the correct move is almost always to fix and
  chain what exists, not to author a fresh pipeline from scratch.
- **Hunt for hardcoded values before arming a timer.** Stage scripts written for one
  manual run commonly pin the exact archive filename and its byte count, so every
  later run aborts. Parameterize by *discovering* the newest archive at run time and
  reading its size from the panel.
- **Re-check the heap setting actually in the path taken.** A known-safe value fixed
  in a recovery/second-pass script is not the value the main script uses. Read the
  main path.
- **A missing back half is the usual gap.** A previous cycle typically proves the
  front half (download → trim → verify → package) and stops at packaging, with
  deploy/start/rotate never scripted. Verify which stages actually exist on disk
  before claiming a pipeline is ready.
- **Prove the unchanged stages still work before scheduling.** Exercise the
  extraction and listing paths against a throwaway directory first; a stage that was
  never re-run since the last cycle can silently depend on data that has moved.
- **Dry-run the destructive half against the previous cycle's artifacts**, never the
  live world, and report the dry-run evidence before arming.
- A scheduled run needs its own player-facing warning (countdown + `save-all` before
  the first disruptive step) and must confirm the server reached `offline` —
  Pterodactyl's stop is asynchronous and a fixed sleep is not confirmation.
- **`--dry-run` never reaches the countdown stage, so the announcement has to be gated
  at the entry point.** A rehearsal flag that stops before the disruptive half leaves the
  warning stage live for anything that walks the real path. Export the announcement
  *only* on a run that is genuinely proceeding, and suppress it when the rehearsal flag
  or an explicit `NO_ANNOUNCE` env var is set.

### The schedule fires in HOST time — verify the zone, then guard it in the script

The cron tool takes a schedule expression and **no timezone field**, so `0 0 * * 5`
resolves to midnight in whatever zone the scheduler's host clock is in. On a host set to
the intended zone this is correct, but the same expression on a UTC host silently moves
the window to evening prime time for players. Confirm the intent, check the host zone
(`timedatectl`, or `/etc/timezone`), and confirm the computed `next_run_at` offset matches
what was asked for — do not infer the zone from the expression alone.

Because the schedule cannot pin a zone, carry the guard in the entry script: read the
host zone, and if it is not the intended one, refuse to run and say why rather than
running at the wrong hour unattended. Log the resolved local time and weekday at the top
of every run so a misfire is visible in the report afterwards.

Verify a claimed fire by reading the job's `last_run_at` and the per-run log timestamps
in both UTC and the target zone. A run that appears to have fired at the wrong hour is
usually a manual invocation, not a schedule misfire — the absence of a `last_run_at`
settles it.

## Unreadable is NOT zero (the destructive-pipeline bug class)

When a wrong classification means **deleting a live world**, every read that gates a
destructive step must distinguish "the value is 0" from "I could not read the value."
This recurred at five levels before the code was sound; fixing one level exposes the next.

1. `except Exception: print(0)` — a read failure becomes the number 0.
2. **Consecutive-only failure counters** — intermittent failures slip past the threshold,
   so a timeout reads as a definite negative. Track a CUMULATIVE counter too.
3. **Orchestrator routing** — fixing the leaf check is not enough if the runner treats
   *any* nonzero exit as "destroy and restore."
4. **`curl … | wc -c`** — counts the ERROR MESSAGE as file bytes. Never infer success
   from a byte count; check the call's exit status and `stat` a temp file.
5. **`api()` not checking curl's own exit status** — HTTP 200 plus a truncated transfer
   reports success with partial data.

Guards that work:

- **Tristate helpers**: print the count on success, print **nothing** on failure; callers
  test for empty before comparing.
- **Semantic exit codes**: `0` ok, `1` **definitely** bad, `2` **UNKNOWN**. Only `1` may
  trigger a destructive path; UNKNOWN always leaves things in place.
- **Point-of-no-return flag** written immediately after the irreversible step, so a
  failure *before* it restarts instead of restoring.
- `iob_log` must write to **stderr** only — callers capture stdout as data.

## The log cannot be read through the panel

`/files/contents` returns **`400 FileSizeTooLargeException`** above a few MB. A mature
Minecraft `latest.log` is 5–7 MB and only grows, so a boot check reading the log through
the panel sees **0 bytes**, finds no `Done` line, and **fails a healthy boot** — which in a
pipeline that auto-recovers means destroying a good deployment. **Read logs over SFTP**
(no size limit). Also: SFTP `ls` on some nodes rejects `--time-style`
(`ls: Invalid flag --`) and its default output is a human date with no year or zone, so
take mtime from the panel listing's ISO-8601 `modified_at`.

**Boot identity beats a `Done` search.** A `Done (...)!` string proves nothing alone — a
stale line from a previous boot satisfies it. Capture the **timestamp on the first line**
of `latest.log` before starting and require it to CHANGE; read the identity and the Done
line from the **same fetched file** so they cannot disagree. Verified stable while the
server runs, so it produces no false positives.

### Post-boot chat monitoring is an incremental-file problem

- Establish the first successful SFTP snapshot as the baseline and ignore its pre-existing lines; scan only bytes appended by later snapshots.
- Track both the previous byte count and a stable first-line identity. If the identity changes, reset the cursor and carry buffer even when the replacement file is the same size or larger; size decrease alone misses valid rotations.
- Join the carry buffer to each delta, scan only newline-terminated records, and retain the trailing partial record. Test both a truncated replacement and an equal-or-larger replacement, because only testing shrinkage leaves the replacement path unguarded.
- Keep consecutive and cumulative fetch-failure counters. If a fetch fails before the initial baseline exists, return `UNKNOWN` on the next successful fetch rather than treating an unknowable interval as pre-existing chat; do not invent a baseline from stale evidence.
- A complaint match is evidence for the parent recovery decision, not authority to mutate the server. Unreadable logs remain `UNKNOWN`; only a fresh, high-confidence complaint with a readable rollback path may enter autonomous recovery.

## Never exercise the disruptive path against live players

On a server where the prune is player-visible, the destructive half has real
consequences that no review can undo: a warning that goes out to the channel, a stop
that kicks everyone, a world swap. Test it deliberately:

- **A rehearsal flag must suppress every outward-facing effect, not just the writes.**
  The player announcement is the easy one to miss because it is "only a message" — and
  it is the one players actually see. Gate it at the entry point, where the rehearsal
  flag is still in scope; a stage script that receives the flag only as an environment
  variable will happily announce.
- **Prefer a single-instance lock plus an explicit suppression switch** over relying on
  the rehearsal flag reaching every stage. A lock that refuses to start while another run
  holds it also stops a test colliding with a real run.
- **Before testing anything in the live half, ask what a player would observe.** If the
  answer is "a warning they will act on" or "a kick", stop and find a way to test the
  logic without the live path — or accept that the announcement will go out and say so
  first.
- **If a test does leak an announcement, verify what actually happened before deciding
  how to answer for it.** Uptime on the resources endpoint distinguishes "we told players
  a restart was coming and nothing happened" from "the server actually restarted"; a
  claimed misfire with unchanged uptime is a message-only event. Report the finding, do
  not quietly retract, and leave the retraction decision to the owner.

## Leftover state must not block the next run

A run that exits without clearing its own progress markers makes the next run refuse to
start. This appears *after* a pipeline is declared finished, because a rehearsal is the
usual thing that runs immediately before the first real one:

- **Clear the marker on every exit path, including the rehearsal path.** If the
  destructive runner refuses to start while a marker exists and is not `complete`,
  whichever path skips that cleanup is the one that will brick the following run.
- **Distinguish marker values by whether the run had live effect.** A rehearsal marker is
  not evidence of an interrupted live run and should be cleared and ignored on the next
  start; a marker from a genuinely disruptive phase must still refuse. Collapsing both
  into "any marker blocks" makes a harmless rehearsal fatal, and treating both as
  harmless discards the safety.
- **Re-check the gates after declaring done, not only before.** List the state directory
  and walk the start-up preconditions one final time. Every stage passing is not the same
  as the next run being able to start.

## Dimension roots

Cover the overworld root plus `DIM-1`, `DIM1`, and any custom dimension under
`dimensions/<namespace>/<dimension>` that has a `region/` dir.

## Archive rotation (the rollback IS the archive)

Deleting the old world leaves the pre-prune archive as the only rollback, so the
archive set is a first-class safety object, not housekeeping. Rotate in this
order and never the other way:

1. Create this cycle's archive of the world being replaced, and **verify it on
the node** (present + plausible size).
2. Only then delete older archives.

Deleting first leaves zero rollback at the exact moment of maximum risk.

Matching must be narrow and role-based, not a generic `world*.tar.gz` glob. The
rollback pool may contain `archive-*.tar.gz`, `world-archive-pre-prune-*.tar.gz`,
`world-YYYY-MM-DD.tar.gz`, `world_<timestamp>.tar.gz`, or panel-native `world.tar.gz`;
exclude `world-trimmed-*` deploy artifacts. Use the pipeline's exact rollback pattern
for the keep-newest decision, then re-assert that pattern on each individual name
immediately before deleting it. If the match count is `0`, or `>1` with no clear
newest/current-run pin, skip and report rather than guessing which file is the rollback
—a pre-flight that finds nothing is a fail-safe, not a bug to force past.

**An owner-stated retention policy still needs the safe ordering spelled out.**
"Delete last week's before making next week's, always keeping this week's" reads
as delete-then-create but must be implemented create-verify-then-delete; restate
the ordering back to the owner and get that reading confirmed before scheduling.

**Confirm which archive is actually the current rollback before arming a timer.**
An archive recorded in a previous session may already be gone. Re-list the panel
root and name the file that is the rollback today; if the newest available
rollback predates the world by weeks, say so rather than implying a fresh backup
exists.

## Evidence gates before announcing

- archive size exact match
- `tar -tzf` exit 0
- per-dimension `below_threshold == 0`, `unreadable_chunks == 0`, `region_anomalies == 0`
- SHA-256 sidecar verifies
- boot identity CHANGED and `Done (...)!` present in the same fetched log
- no chunk/region load errors

`running` from the resources endpoint is NOT readiness — only `Done` is.

## Review loop for a destructive unattended job

Iterated independent review is what makes this class of job safe, and it needs to be
driven properly:

- **Ask for a GO/NO-GO verdict, not "any concerns."** Rounds that asked for findings
  produced lists; the round that asked for an explicit verdict produced one.
- **Give the reviewer a bug CLASS to sweep, not one instance.** Once a defect appears,
  ask it to hunt the same class exhaustively across every file — the same bug was found
  at five levels in this pipeline, each time one step from the previous fix.
- **Correct the brief when you learn something mid-review.** A brief that stated a false
  platform fact (an unsupported `ls` flag) had the reviewer assessing superseded code.
- **State the trajectory when the curve bends.** Reporting findings-per-round (8→12→12→7→7→7→5→2→3→1→1)
  lets the reviewer say "design is sound, remainder is residual risk" instead of hunting
  indefinitely.
- **A comment claiming behaviour is not behaviour.** Twice the code carried a comment
  describing a guard that was never implemented, and review caught it both times. Verify
  every promise a comment makes actually exists.
- **Independent review cannot see residual live state.** Twelve rounds of read-only review
  of the scripts found real defects but never the marker a rehearsal had left on disk,
  because that state is produced by a run rather than present in the code. Re-check the
  runtime state the workflow depends on after the code is clean.
- **Expect a real bug from knowledge a previous session left behind.** A prior manual cycle
  did the husk cleanup by hand; the scripted pipeline silently lacked it and would have
  failed the verification gate. Anything done manually in a rehearsal must be checked for
  a scripted equivalent before scheduling.
- **Treat reviewer transport completion as unproven until the result is read back.** A
  process exit of `0` proves only that the reviewer process ended; parse the durable JSON,
  verify its candidate digest matches the frozen packet, require the explicit verdict and
  inspect every finding/blocker before accepting the candidate.
- **Every material repair creates a successor candidate.** Recompute the manifest digest,
  rerun parent gates and the dry-run against that exact successor, then obtain a fresh
  independent review; never carry a prior verdict across a changed monitor, deploy,
  archive, or recovery path.

## Reporting

Lead with: rollback artifact path + size, deleted criterion, present chunks vs
before, whether any chunk under threshold remains, server state, boot result.

## Discord announcements

No send tool is registered; post via the bot REST API using
`DISCORD_BOT_TOKEN` from `~/.hermes/.env` (never print it) and verify by
reading the message back.

**Check a channel is public before linking it.** `list_channels` shows the
category; ADMIN/MODERATION channels are invisible to players. Announcements go
to `#📣┃announcements` (`1556814104247672873`); support questions point at
`#🎫┃open-ticket` (`1557239992680710262`).
