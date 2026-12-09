# Handing the owner a testable pack, and bisecting one that crashes

A pack that builds is not a pack someone can test. These are the steps that make the difference between "here is a
.zip" and "here is a build your owner can prove or disprove in five minutes".

## 1. Bundle first-party jars — they are not on a CDN

A `.mrpack` normally lists remote files with hashes, and the launcher downloads them. Our own mods have no published
files, so they must be shipped inside the archive:

```text
overrides/mods/<our-mod>-<version>.jar ...
```

Rebuild the archive from the previous pack rather than from scratch (keeps the resolved third-party index intact):
copy every entry except `modrinth.index.json` and any existing `overrides/mods/*`, add the current jars, bump
`versionId`/`name` in the index, then verify with `zipfile.testzip()` and hash the result. Record each bundled jar's
SHA-256 in the handoff notes — that is what later proves the shipped jar is the one that was gated.

## 2. Prefer patching the owner's live instance in place

When the owner already imported the pack, do not make them re-import 20 MB for a one-jar fix:

```text
%APPDATA%/gdlauncher_carbon/data/instances/<pack>/instance/mods/       # GDLauncher Carbon
```

Copy the old jar to `mods-backup-<HHMM>/`, replace it, and report the new jar's hash. Then also rebuild the archive so
the distributable matches — the instance and the archive must not drift.

## 3. Ship a numbered test checklist, not a changelog

`TESTING.md` beside the archive, with items the owner can tick in order and a specific pass criterion each, e.g.
client boots with no GeckoLib model/animation error in `logs/latest.log`; the boss renders; hitbox matches the body;
idle plays and does not freeze; attack and projectile fire; boss bar and phases; loot; each mod's own command. State
which items **cannot** be proven by a build or a dedicated-server boot and why — a client-only model or command-packet
failure is exactly that class.

## 4. Bisect packs beat asking the owner for a log

When a defect is "only in creative" or "only with cheats", build three sibling packs that subtract first-party mods
one at a time (`A` = base mod only, `B` = +core, `C` = +core+bond), each with its own `versionId`. The first pack that
reproduces names the culprit in one launch. Ship them with one sentence of instructions: "create a creative world in A;
if it crashes the fault is upstream of our mods; if not, repeat in B, then C."

## 5. Read the launcher log yourself before asking

If the pack is on this host, the crash is on disk:

```text
%APPDATA%/gdlauncher_carbon/data/instances/<pack>/instance/logs/latest.log
%APPDATA%/gdlauncher_carbon/data/instances/<pack>/instance/crash-reports/
```

Grep the exact kick/disconnect string from the owner's report, then read the nearest stack above it — the visible
message is usually several frames from the cause. Asking for a pasted log when the file is local wastes a round trip.

## 6. Do not upgrade a claim because the build passed

Compilation, static validation, packing and a dedicated-server boot all pass a model that fails to load in a client.
Report the boundary explicitly: "jar verified byte-for-byte inside the archive; client load unverified" — and mark
feature wiring that exists as assets but has no selector (e.g. six variant skins installed, one texture resolved) so
the owner is not surprised in-game.
