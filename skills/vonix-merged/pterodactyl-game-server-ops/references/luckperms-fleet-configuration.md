# LuckPerms fleet configuration — groups, prefixes, ops→admin, verification

Use this reference any time the operator asks to configure LuckPerms across multiple servers: set up `default`/`admin`/`owner` groups, apply a consistent prefix style, roll every `ops.json` entry into `admin`, or pin specific accounts (e.g. `OGPargon`, `Chip1st`) to `owner`. It also covers the two non-obvious verification pitfalls that will otherwise waste a full round of console commands.

## Standing style (WeedMeister 2026-07-03)

Operator wanted "green [member]" plus "grayish [] for HTTYD", then corrected mid-session to **use Berk's grayish-bracket style everywhere**. Standing recipe now:

| Group | Prefix (legacy `&` codes) | Priority | Weight |
|---|---|---|---|
| `default` | `&8[&aMember&8]&r ` | 10 | 0 |
| `admin` | `&8[&bAdmin&8]&r ` | 100 | 100 |
| `owner` | `&8[&6Owner&8]&r ` | 1000 | 1000 |

`owner` inherits `admin` (`lp group owner parent add admin`). Every op from `ops.json` becomes `admin`. `OGPargon` + `Chip1st` become `owner` on every server. Vanilla OP status is not touched — LP groups are additive.

Trailing space in the prefix is mandatory (otherwise the player name butts against the closing bracket). Never use raw `§` in the prefix — VSU chat formatter normalizes `&` codes; raw section signs render literally in some chat mods.

## Pitfall 1: `lp <group> meta info` STRIPS `&` codes in its console echo

The console shows `'[Member] '` even when the stored prefix is `'&8[&aMember&8]&r '`. This is cosmetic — the data on disk is correct. **Do not re-send commands to "fix" it.** Verify via `lp export` instead:

```bash
# 1. From the server console:
lp export lp-verify.json.gz

# 2. LP writes to /config/luckperms/. The Client API rejects listing the
#    hidden subdirs directly (yaml-storage/, json-storage/, h2-storage/ all 500),
#    but the file lands in /config/luckperms/ itself. Note: LP appends its own
#    ".json.gz" so if you passed "lp-verify.json.gz" the actual file is
#    "lp-verify.json.gz.json.gz". Adjust when downloading.

# 3. Fetch via signed download URL (works around FileSizeTooLargeException):
GET /api/client/servers/<sid>/files/download?file=/config/luckperms/lp-verify.json.gz.json.gz
# returns {attributes.url: signed wings URL} — GET that URL, gzip.decompress, json.loads

# 4. Inspect groups[<group>].nodes for entries like:
#    {"type":"prefix","key":"prefix.10.&8[&aMember&8]&r ","value":true}
#    That confirms storage is correct regardless of what `meta info` echoed.
```

`scripts/lp_export_verify.py` in this skill automates the export → download → decode round trip and prints the stored prefix/weight/displayname/parent nodes for `default`, `admin`, `owner` in one call.

## Pitfall 2: `lp user <name> parent add` fails for players who never joined

If a player has no LP user record yet, `lp user Chip1st parent add owner` prints `A user for Chip1st could not be found.` and does nothing. The fix is to target by **Mojang UUID** — LP happily creates the user record when the UUID is well-formed, so the group assignment sticks before the player's first join.

```
# Resolve name -> dashed UUID via Mojang (no auth needed):
GET https://api.mojang.com/users/profiles/minecraft/<name>
# Response: {"id":"0a1ff0f4848e46ae9b5727369b685d40","name":"OGPargon"}
# Dash it: 8-4-4-4-12 -> 0a1ff0f4-848e-46ae-9b57-27369b685d40

# Then:
lp user 0a1ff0f4-848e-46ae-9b57-27369b685d40 parent add owner
# LP: "0a1ff0f4-... now inherits permissions from owner (Owner) in context global."
```

Names with no current Mojang profile (renamed / deleted accounts) return 404 — surface those to the operator by name so they can supply the current IGN. Do NOT skip silently; a "successful" run that quietly excluded 3 ops is worse than a run that flags them.

Known UUIDs worth caching in the script (owners):
- `OGPargon` → `0a1ff0f4-848e-46ae-9b57-27369b685d40`
- `Chip1st`  → `a110c0de-06c4-430f-9b85-7dc80cf42daa`

## Pitfall 0: `config/luckperms/` existing does NOT mean LuckPerms is loaded

A live `config/luckperms/` directory with a current `luckperms-h2.mv.db` mtime is leftover
state from a previous install, not evidence the plugin is present now. The jar can be gone
while the data store stays. Confirm from the boot log before planning any group work:

```text
[Forge PermissionAPI]: Unable to find configured permission handler luckperms:permission_handler,
                       will use forge:default_permission_handler
[<other mod>/]: LuckPerms not on classpath — falling back to op-level (>= 3)
```

Either line is definitive. Two consequences worth reporting loudly:

- Any other mod on that server that gates on LuckPerms has silently degraded — check whether
the degradation widens permissions (an op-level fallback can be stricter or looser than the
LP groups it replaced; state which).
- Any LP-group-gated mod you install will be inert until LP is restored **and** the named
groups exist.

Do not infer installation from `/mods` filename absence alone either — confirm from the log,
because a jar can be present but fail to load.

## Reading the group set without the LP CLI

When the jar is absent there is no `lp` command, but the H2 store still answers the question
"do the groups the config expects exist?":

```python
blob = download("/config/luckperms/luckperms-h2.mv.db")   # signed URL, see below
import re
sorted({m.group(0).decode() for m in re.finditer(rb"group\.[a-z0-9_.\-]{2,24}", blob)})
```

A store containing only `group.admin`, `group.default`, `group.manager`, `group.mod`,
`group.moderator`, `group.owner` proves the rank groups a gated mod names (e.g. `supporter`,
`patron`, `alpha`, `omega`) were never created. Report that as a separate prerequisite blocker
from the missing jar — a correct install alone would still yield zero eligible players.

H2 stores are not text, so treat hits as strong indicators rather than a parseable inventory;
confirm membership changes through `lp export` once LP is back.

## Accessing panels from Oro's read-only profile

Oro's `pterodactyl` / `pterodactyl2` blocks may reference credentials as `${VAR}` indirection
rather than literals. A hand-rolled probe that reads the config value directly sends the
literal string `${PTERODACTYL_CLIENT_API_KEY}` as the bearer token and gets **HTTP 401** —
that is a resolution bug in the probe, not bad credentials. Resolve the name against the
profile `.env` before use, and keep the value inside the process (never print it):

```python
if key.startswith("${") and key.endswith("}"):
    key = profile_env()[key[2:-1]]
```

Also parse the YAML blocks by line prefix (a block runs from `  <name>:` until the next line
that is non-empty and not indented four spaces), not by `split("\n  ")` — nested `args:` and
`tools:` lists break naive splitters.

Useful read-only roster call sequence per panel: `/` (servers) → `/servers/<id>` (`name`,
`status`, `is_suspended`) → `/servers/<id>/resources` (`current_state`). A **409
`ServerStateConflictException` with `is_suspended: true`** means the server is suspended, not
broken — report `suspended` and stop probing that server's files.

## Multi-panel discipline (mandatory)

Vonix currently spans two panels — `servercheap` (`PTERODACTYL_PANEL_URL` + `PTERODACTYL_CLIENT_API_KEY` in `/root/.hermes/.env`) and `kineticpanel` (`PTERODACTYL_KINETIC_API_KEY`, URL is `https://kineticpanel.net`). Always process both. Always exclude `fd02e4d8` (Cobblemon-Journeys) unless the operator explicitly authorizes it that turn.

The reusable script `scripts/lp_fleet_setup.py` reads both panels via env, discovers running servers, pulls each server's `/ops.json`, resolves every op + owner to a dashed UUID, and issues the standard command sequence on each server.

## Command sequence per server (idempotent)

```
lp group default setdisplayname Member
lp group default setweight 0
lp group default meta setprefix 10 "&8[&aMember&8]&r "

lp creategroup admin 100 Admin
lp group admin setdisplayname Admin
lp group admin setweight 100
lp group admin meta setprefix 100 "&8[&bAdmin&8]&r "

lp creategroup owner 1000 Owner
lp group owner setdisplayname Owner
lp group owner setweight 1000
lp group owner meta setprefix 1000 "&8[&6Owner&8]&r "
lp group owner parent add admin

# per op (UUID form when possible):
lp user <uuid-or-name> parent add admin

# owners on every server:
lp user 0a1ff0f4-848e-46ae-9b57-27369b685d40 parent add owner
lp user a110c0de-06c4-430f-9b85-7dc80cf42daa parent add owner

# verification (produces the misleading echo — see Pitfall 1):
lp group default meta info
lp group admin   meta info
lp group owner   meta info
lp group admin   listmembers
lp group owner   listmembers
```

Every command is safe to re-run — `creategroup` on an existing group prints `already exists!` and moves on; `parent add` on an existing parent prints `already inherits from` and moves on.

## Reporting the result

When reporting to the operator include:

1. Per-server LP jar version detected (useful because 5.4.x vs 5.5.x behavior differs on NeoForge).
2. Per-server op count and whether any op had no Mojang profile (surface those names — don't hide them).
3. Confirmation of storage via `lp export` on at least ONE representative server (proves the codes are on disk, not just in the misleading `meta info` echo).
4. Explicit note that vanilla `/ops.json` was not touched — LP admin group is additive.

## Related pitfalls

- `PureWateru` vs `PureWatereU` type near-duplicates in `ops.json` are almost always a single account that renamed. Surface both to the operator; pick the one with a current Mojang profile and offer to `/deop` the stale entry.
- `MONKEMAN4673`, `Adnan2004` style all-caps or numeric-suffix legacy names often no longer resolve — same handling: surface, don't silently skip.
- LP export path quirk: if you pass `lp-verify.json.gz` the file lands as `lp-verify.json.gz.json.gz` because LP always appends its own extension. Handle both spellings when discovering the file.
