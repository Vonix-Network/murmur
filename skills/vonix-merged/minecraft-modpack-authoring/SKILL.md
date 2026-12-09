---
name: minecraft-modpack-authoring
description: Use when authoring a modpack with packwiz pins.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-modpack-authoring sha256:461e629ed139a32b; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Authoring a modpack (packwiz as source of truth)

Scope: you are *building* a pack — choosing pins, keeping metadata in a repo, exporting
for CurseForge/Modrinth. Hosting a pack someone else built is `minecraft-modpack-server`;
finding candidate mods is `minecraft-mod-discovery`.

**The governing rule: packwiz reports success on operations that silently did nothing or
resolved the wrong file. Trust the resulting `.pw.toml`, never the exit code.** A batch run
reported 31 adds succeeded while two mods were never added and one resolved to the wrong jar
for the target MC version. The failure mode is quiet, so a green run is not evidence.

## 1. Install

packwiz publishes **no GitHub releases** — `releases/latest` and the releases API both come
back empty, so a `releases/latest/download/...` URL 404s. Binaries come from CI artifacts:

```sh
curl -sL -o pw.zip 'https://nightly.link/packwiz/packwiz/workflows/go/main/Linux%2064-bit%20x86.zip'
unzip -o pw.zip -d /tmp/pw && cp /tmp/pw/packwiz ~/.local/bin/ && chmod +x ~/.local/bin/packwiz
```

`packwiz --version` is not a flag — use `packwiz` bare, or `packwiz init --help`.

## 2. Scaffold

`packwiz init` prompts for a version and dies with `Error reading input: EOF` in a pipe.
Feed it:

```sh
printf '1.0.0\n' | packwiz init --name "<Pack>" --author "<Author>" \
  --mc-version 1.21.1 --modloader neoforge --neoforge-version <exact-version>
```

`pack.toml` then carries `[versions] minecraft` and `neoforge`. Pin the *exact* loader build
you gated against — a float like `latest` re-resolves later and invalidates the boot evidence.

## 3. Adding mods — CurseForge needs explicit ids

`packwiz curseforge add <slug>` **fails for many large projects** even with a valid API key
present (`No projects found!`). The FTB family is the reliable example. Use ids:

```sh
export CURSEFORGE_API_KEY="$CURSEFORGE_API_TOKEN"   # read from the profile env file
yes | packwiz curseforge add --addon-id <projectId> --file-id <fileId>
```

Two things bite here:

- **`yes |` is required.** With dependency resolution on, packwiz prompts
  `Would you like to add them? [Y/n]:` and in a non-tty it prints
  `Failed to prompt user: EOF` and **adds nothing** — again with a plausible-looking log.
- `--addon-id` alone is not enough when you want a specific build; pass `--file-id` too, or
  you get whatever the project's current release is.

## 4. Version resolution picks the wrong file — verify, then hand-pin

packwiz resolves Modrinth versions by release date. When a project publishes two channels
under one MC version (a generic `1.21.x` artifact and a proper `1.21.1` build), the older
generic jar often has the newer date and wins. packwiz even warns:

```
Warning: Modrinth versions for <project> inconsistent between latest version number
and newest release date (2.6.2 vs 2.5.8)
Project "<project>" successfully added! (<generic-jar>)
```

That warning is the signal, and **`--version-id` / `--version-filename` are ignored** in
favour of the slug-resolved version. Write the pin by hand from the Modrinth API:

```sh
curl -s "https://api.modrinth.com/v2/version/<versionId>" | python3 -c \
  'import json,sys; v=json.load(sys.stdin); f=v["files"][0]; print(f["filename"], f["url"], f["hashes"]["sha512"])'
```

```toml
name = "<Project>"
filename = "<exact-filename>.jar"
side = "both"

[download]
url = "<cdn url>"
hash-format = "sha512"
hash = "<sha512>"

[update]
[update.modrinth]
mod-id = "<projectId>"
version = "<versionId>"
```

The `[update]` block matters: without it a later `packwiz update` re-resolves and silently
undoes the hand pin. Then `packwiz refresh` and re-audit.

## 5. Required dependencies are NOT reliably auto-resolved

packwiz adds dependencies it can see, but a required dep declared only in the jar's
`neoforge.mods.toml` can be missed entirely. The pack then **boots on the client and dies on
the dedicated server** with:

```
Error during pre-loading phase: Mod <x> requires <lib> <range> or above
Currently, <lib> is not installed
```

Close it by reading the declarations rather than trusting the add:

```sh
unzip -p mods/<jar>.jar META-INF/neoforge.mods.toml | grep -E 'modId|versionRange|type'
```

Every `type = "required"` entry must be present. Same pass catches version-range misses —
pick a file inside the declared range (`[21.1.1-2,21.1.1-3)` excludes both endpoints).

## 6. `side` defaults to `both`, which breaks dedicated servers

A bare add writes `side = "both"`. Client-only rendering/UI mods then land on the server,
where a mod that registers a ModLauncher transformation service kills the boot at bootstrap
(a sodium jar produces `ImmediateWindowHandler/]: Invoking bootstrap method sodium` and the
process exits during mod loading).

Set the side in the pack metadata — not just in a test `mods/` directory, or it ships broken:

```toml
side = "client"
```

Client-only in practice: renderers and shader/frame mods, HUD/minimap, recipe and tooltip
viewers, particle/culling optimisers. Gameplay-affecting mods stay `both`.
`scripts/fix-sides.py` in this skill rewrites only the `side =` line and never touches pins.

## 7. Exports leak the build tree — and can bury your own mods

Anything in the pack dir that is not a mod/config ships as an `overrides/` entry — including
your own helper scripts, **test rigs, worlds and logs**. An ignore list that names only
`scripts/` and archives will happily package a materialised test server and its world: one export
came out at 1.9 GB instead of 29 MB because `boottest/` and `client/` were in scope.

```
scripts/
boottest/          # materialised test server + world
client/            # test client instance
naturalgen/
libs/
mods-live/         # any staging dir a materialise script writes
__pycache__/
*.pyc
*.log              # per-run client/server captures
launch_cmd*.json
proof-*.py
run-client.sh
*.mrpack
*.zip
```

**Bundled first-party jars must sit in `mods/` at the pack root, and nowhere else.** packwiz maps
pack-root paths 1:1 into `overrides/`, so only `mods/` becomes `overrides/mods/` — which is the
only path the game reads. A tidier-looking `firstparty/shipped/mods/` exports fine, reports
success, and produces an instance where **every one of those mods silently fails to load**. Ship
unpublished companion jars by copying them into the pack's own `mods/` directory (packwiz indexes
non-`.pw.toml` files as bundles), not into a namespaced subdirectory.

**Verify the export by whitelisting what may appear, never by blacklisting what should not.** A
pattern blacklist passed an export carrying client logs and a `__pycache__` because it enumerated
the contaminations someone thought of. Invert it: treat `overrides/` as closed, allow only the
known directories (`overrides/mods/`, `overrides/config/`, pack docs), and fail on every other
path. `scripts/verify-export.py` in this skill does exactly this.

Assert on the unpacked artifact, all of:

1. each first-party jar exists **as a file**, non-zero, and its hash matches the jar you proved;
2. every jar resolves under a loadable `overrides/mods/` — a jar in any other subdirectory is a
   failed install, not a cosmetic issue;
3. no quest/datapack files unless the scope says there are (an empty feature set means *no files*,
   never a malformed stub — a `{"version":1}` placeholder is worse than absent because it looks
   deliberate);
4. shipped config pins present and holding their pinned value;
5. no duplicate jar basenames across index and overrides;
6. `modrinth.index.json` MC/loader pins match the versions you gated;
7. the catalog-entry count plus bundled jars equals the mod count you expect on install.

A small export is not automatically a broken one: catalog mods download from their catalogs rather
than being bundled, so a pack whose only bundled files are a handful of CF jars and your own
companions is correctly a few tens of MB.

## 8. Boot the pack before calling it built

Metadata being well-formed proves nothing about fetchability or loadability. Materialise
every mod, then boot from the materialised set.

**Read `env` from `modrinth.index.json` when you materialise — a real launcher does, so your
script must match it.** Every index entry carries
`"env": {"client": "required", "server": "unsupported"}` (or `both`/`optional`). Downloading
all entries unconditionally builds a `mods/` directory no launcher would produce, and the
resulting crash then looks like an export defect when it is a harness defect: a materialised set
that kept Sodium died on a dedicated server at
`ImmediateWindowHandler/]: Invoking bootstrap method sodium` with no crash report and a log that
stops mid-boot, while the same export installs correctly. Print the `env` map and exclude
`server: unsupported` entries before a server boot; if the export says `client` and your server
mods dir contains the jar anyway, the fault is in the materialise script, not the pack.

**Boot the environment the pack is for.** A player pack ships client-only mods and is validated
as a client reaching the main menu; a server pack is validated as a dedicated server reaching
`Done`. Booting a player pack as a server tests nothing and always fails — and the inverse
matters too, because a client boot proves loading, not playability.

1. Download each pinned file and **verify its recorded hash** — a mismatch is a corrupt or
   wrong-artifact pin.
2. Some entries carry no direct URL (CurseForge manifests bundle those jars under
   `overrides/mods/`); pull those out of the export instead of re-deriving CDN paths.
3. Boot with `server: unsupported` entries excluded (server), or the whole set (client), and
   require `Done (Xs)!` — or a created texture atlas for a client — plus `0 [ERROR]`/`0 [FATAL]`
   and no `Missing or unsupported mandatory dependencies`.
4. Re-read the boot install's jar hashes to confirm the pack you booted is the pack you
   pinned — a hand-fix or a re-resolving command may have changed it underneath you.

### Delivery is an install step, and it has its own authority

A bundled `.mrpack` for a real pack can exceed Discord's **unboosted** 25 MB attachment ceiling
(27.8 MB for a 48-mod pack). Check the actual limit before designing around it — a Boost-level
guild raises the ceiling (Level 3 gives 100 MB for everyone, bots included), in which case the
bundled file is deliverable directly and no hosting is needed. Otherwise **the delivery path must
be planned before the pack is finished** — it is not a packaging detail you discover at the end.
Three shapes, in preference order:

1. **packwiz installer URL** — publish `pack.toml` + `index.toml` + `mods/*.pw.toml` + the
   first-party jars. Mods come from their own catalogs on first launch. For a 48-mod pack this
   file set is ~250 KB instead of 28 MB, and an update is one changed `index.toml` the launcher
   syncs on next start. This is the standard and the default recommendation.
2. **Bundled `.mrpack`** — simplest for the player (drag onto the launcher), but needs a
   destination that accepts the full size and re-imports on every update.
3. **Private repo** — versioned and reviewable, but needs clone access rather than drag-and-drop.

**Any of the three needs a destination the owner grants — hosting is a separate authority from
the build, so do not treat "where does this go" as yours to decide.** Assemble the installer file
set in a `dist/` directory while waiting so publishing is a copy, not a rebuild, and record the
options plus exactly what each needs from the owner in a `HOSTING.md` beside it:
```
dist/
  pack.toml
  index.toml
  mods/*.pw.toml     # every catalog pin
  mods/*.jar         # first-party companions only
  README.md          # player install steps (Prism/MultiMC + manual bootstrap)
  HOSTING.md         # options, what each needs, post-upload checks
```

**A hand-installed jar is a bridge, never a delivery.** Dropping a fixed mod jar into a player's
`mods/` directory makes the symptom disappear and is the fastest way to unblock a private test — but
no manifest knows about that file, so the next pack update silently reverts it and the same bug
returns and is re-reported as new. When a companion is fixed, the durable artifact is a re-exported
pack carrying the rebuilt jar; offer the loose jar alongside it only as the immediate workaround, and
say plainly which one is which.

**After any upload, fetch it back over the public URL and compare `index.toml`'s hash against
the local copy** before handing the URL to anyone. A truncated or stale upload looks correct in
a file manager and fails silently at the player's launcher — the read-back is the only check
that sees what the player will actually get.

## 9. A pack that boots is not a pack whose mods are enabled

`Done (Xs)!` plus zero errors means nothing was rejected — it does not mean the mods you added are
running. A jar can sit in `mods/` and never load: wrong `side` for the environment, a disabled-flag file,
or a dependency that satisfied itself from an unrelated jar. Read the mod list, not the absence of
errors:

```sh
grep -E 'Mod List' -A 200 logs/latest.log | head -60     # or the discovery SCAN lines
grep -c 'Found mod file' logs/latest.log
```

Assert the count against the number you staged, and assert your own mod ids appear. For a pack you
built, this is the difference between "loads" and "the feature exists".

## Pitfalls

- **A failed boot is not automatically "the wrong test" — name the exception before blaming the
  harness.** Read the *head* of the failure, not the tail: the exception type, or the last
  `DEBUG`/`TRACE` line before the log stops, names the culprit when no crash report is written.
  Then check whether your own rig respected the pack's metadata (`env`, `side`) before concluding
  either "bad test" or "bad export" — both wrong calls are cheap to make and expensive to un-say.
- **A verification script that mutates the pack can undo the fix it is verifying.** A checker
  that re-`add`ed a project silently re-pinned it to the wrong version after the fix. Keep the
  authoritative audit strictly read-only (read `.pw.toml`, assert filename + hash), and keep
  any add-capable script separate, running it only when adding.
- **A jar in `mods/` is not automatically a jar that loads.** Path correctness is a separate
  assertion from presence: confirm each expected mod sits directly under `mods/` (in the pack tree)
  or `overrides/mods/` (in the export). A subdirectory anywhere else exports cleanly and loads
  nothing, and no error names it.
- **The export is the artifact; the pack dir is not.** Everything you know about the build is
  knowledge about the source tree. Open the `.mrpack`, unpack it, and assert on what an installer
  would actually place — contamination, placement and pins all live only in the packaged result.
- **Assert on the resolved artefact, not the exit status.** Correct shape: parse each
  `mods/*.pw.toml` with `tomllib`, require an expected version token in `filename`, require a
  `download.hash`, and fail loudly listing every mismatch. Print `N verified / M failed`.
- **Falsify the checker before trusting a pass.** Feed it a deliberately wrong expected token
  and confirm it fails. An audit that has never failed is indistinguishable from one that
  cannot fail.
- **A shell heredoc writing Gradle/config placeholders expands them.** `$mod_license` inside an
  unquoted `<<EOF` becomes empty; a `${file.jarVersion}` reaches the file as-is only if you
  escape it (`\${file.jarVersion}`) or quote the heredoc delimiter (`<<'EOF'`).
- **`packwiz remove <slug>` then re-add is not atomic** — if the re-add fails you are left
  with no entry at all. Confirm the file exists after any remove/re-add cycle.
- **Re-resolving commands are a pin regression risk.** `packwiz update`, and any add that
  re-resolves an existing project, can move a hand-pinned entry. Re-run the read-only audit
  after every mutation, not just after the build.

## References

- `scripts/audit-pins.py` — read-only pin audit: expected-version table, filename and hash
  assertions, loader/MC sanity, and the shipped-config check. Extend the `EXPECT` map per pack.
- `scripts/fix-sides.py` — rewrite only `side =` for client-only mods; never touches versions.
- `scripts/verify-export.py` — unpack an exported `.mrpack` and assert on the artifact: first-party
  jars present with expected hashes, every jar in a loadable `overrides/mods/`, no contamination
  (whitelist-based), no unintended quest files, shipped config pins, duplicate detection, and
  index MC/loader pins. Run it after every export; exit non-zero on any problem.
