# SFTP-batch modpack swap (large mods+config trees)

When a modpack update ships a full `/mods` (hundreds of jars) + `/config` (hundreds of
entries, 100s of MB) tree, the MCP `rename_file`/upload tools are unworkable — MCP rename
handles one entry at a time with no directory-move, and per-file MCP upload is far too slow.
Use **direct SFTP-batch via a per-server paired ed25519 key**. Verified 2026-07-12 on
Linggango (`01a15f29`, TGH/servercheap) deploying a 444-jar / 523 MB-config hotfix.

## Prerequisites

- Per-server SFTP key already paired with the panel (see `scripts/generate_sftp_key.sh`).
  Key path convention: `/root/.ssh/ptero_<pack>_ed25519`.
- SFTP endpoint + username from `get_server_info`:
  - host/port under `attributes.sftp_details` (e.g. `us33.thegamehosting.com:2022`)
  - **username = `<panel-account-username>.<server-id>`** (e.g. `jkggeawt.01a15f29`).
    Get the account username from `get_account` (`attributes.username`), NOT the server name.
- Server confirmed **offline** (`get_server_utilization` → `current_state: offline`, RAM 0)
  before ANY file mutation. Never mutate `/mods` while the JVM holds locks.

## Swap sequence (rename-not-delete)

1. **Timestamp once**, reuse for every backup dir: `TS=$(date -u +%Y%m%dT%H%M%SZ)`.
   Match the existing prod convention `<dir>.pre-<packver>-<TS>` (prior backups already on
   disk show the pattern, e.g. `mods.pre-6.5.3-<ts>`).
2. **Server-side rename** current dirs to backups (instant, reversible, no re-upload):
   ```
   sftp> rename mods   mods.pre-<ver>-$TS
   sftp> rename config config.pre-<ver>-$TS
   ```
3. **Create fresh target dirs**, then `put -r`:
   ```
   sftp> mkdir mods
   sftp> cd mods
   sftp> lcd /root/staging/<pack>/mods
   sftp> put -r *.jar
   sftp> put -r .connector      # if Sinytra Connector present
   ```
   Run the big transfers with `terminal(background=true, notify_on_complete=true)`.
4. Repeat for `config` (`put -r *`).
5. **Verify remote counts** after each upload before proceeding:
   ```
   sftp> ls -1 mods    # pipe through grep -c '\.jar$'  → must equal staged jar count
   sftp> ls -1 config  # entry count must equal local staged top-level count
   ```

## Interrupt / resume

`put -r *` overwrites files it re-encounters, so a killed or dropped upload is **safe to
re-run against the partial destination** — it completes the missing entries. After a resume,
re-verify remote count equals the local staged count and scan the upload log for
`error|denied|no such|permission`.

## Live-vs-staged Vonix config restore (CRITICAL)

A staged pack's `/config` carries **default / boot-test** Vonix config (LuckPerms, Viscord,
VSU, VonixGuardian), NOT the live production state. Blindly landing it wipes real
permissions/bindings. The staged LuckPerms `luckperms-h2-v2.mv.db` is the tell — it will be a
tiny fresh DB, not the production one.

Restore discipline after the staged config upload lands:

1. **Download** (copy, non-destructive) the live Vonix items from the `.pre-<ver>-$TS` backup
   into a local temp dir with `get -r` — do NOT `rename` out of the `.pre` backup (that would
   gut the rollback set):
   ```
   sftp> cd config.pre-<ver>-$TS
   sftp> get -r luckperms
   sftp> get -r viscord
   sftp> get -r vonix_server_utilities
   sftp> get -r vonixguardian
   sftp> get vonix_server_utilities.properties
   ```
2. **Move the staged-default Vonix items aside** into a root-level holding dir (NOT into the
   `.pre` backup): `mkdir config.staged-vonix-<ver>-$TS` then `rename config/<item>
   config.staged-vonix-<ver>-$TS/<item>` for each of the 5.
3. **Upload the live copies** into active `/config` (`put -r`).
4. **Verify** each of the 5 items is present in active `/config` and the LuckPerms `.mv.db`
   byte-size matches the local source. Note LuckPerms may carry a nested `luckperms/luckperms/`
   subdir — copy the whole tree verbatim.

The Vonix config item set (Forge 1.20.1 packs): `luckperms/`, `viscord/`,
`vonix_server_utilities/`, `vonixguardian/` (dirs) + `vonix_server_utilities.properties` (file).

## Preservation contract — never touch on a mods+config swap

`world/`, root-level mod DBs (e.g. `vonixguardian.db`), player state (`ops.json`,
`whitelist.json`, `banned-*.json`, `usercache.json`, `usernamecache.json`), launcher contract
(`server.jar`, root `unix_args.txt`, `run.sh`, `user_jvm_args.txt`), and operator rollback
tarballs (`*.tar.gz`). Confirm their sizes/mtimes are unchanged in the pre-start listing.

## Launcher contract nuance

The panel egg (e.g. "Minecraft Version Changer Forge") invokes `@unix_args.txt` at root; a
staged pack's `run.sh` instead points at nested
`libraries/net/minecraftforge/forge/<mc>-<forge>/unix_args.txt`. When both pin the **same
Forge version** with identical library trees, keep prod's existing launcher files untouched —
the hotfix delta is mods+config, not the launcher. A stale pack `README` (wrong Forge/Java)
is not authoritative; the actual pinned `--fml.forgeVersion` and a passing boot test are.

## Start + verify gate

Start via power action, then poll to a hard success gate: state `running`, log contains
`Done (`, all expected Vonix mods log init lines, no `Exception in thread "main"` / crash
report / silent Sinytra exit. Fetch big `latest.log` via SFTP `get` (MCP `read_file` hits a
size cap). Benign expected signals: VSU SLF4J-NOP init, VG `getServerDirectory() reflection
failed` WARN, and stale player-stat/advancement warnings for the mods the hotfix removed.

## Rollback (if verify fails)

While confirmed offline: rename active `mods`/`config` to `.failed-<ver>-<newTS>`, rename the
`.pre-<ver>-$TS` backups back to `mods`/`config`, start, verify prior environment. Never
delete either set; never touch `world`/DBs.
