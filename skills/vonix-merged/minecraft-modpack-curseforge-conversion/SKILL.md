---
name: minecraft-modpack-curseforge-conversion
description: Use when porting a Modrinth pack to CurseForge.
license: MIT
author: Venix / Vonix
version: 1.0.0
category: minecraft
---

<!-- provenance: hermes-oro:minecraft/minecraft-modpack-curseforge-conversion sha256:0ffeb7a735282c06; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: platforms -->
# Modrinth-to-CurseForge modpack conversion

## When to Use

- an owner wants a Modrinth `.mrpack` published on CurseForge;
- a pack must be audited for CurseForge submission eligibility;
- some mods have no CurseForge project and must be resolved, replaced, or removed.

## The two formats are not interchangeable

- **Modrinth `.mrpack`**: ZIP whose root holds `modrinth.index.json` (per-file
download URLs with SHA-1/SHA-512 hashes) plus optional `overrides/`.
- **CurseForge**: ZIP whose root holds `manifest.json`
  (`manifestType: minecraftModpack`, `minecraft.version`, `minecraft.modLoaders`,
  and a `files` array of `{projectID, fileID, required}`) plus `overrides/`.

CurseForge files are referenced by **numeric ID only** — never by filename or URL.

## Loader-version string

The manifest loader id for NeoForge is `neoforge-<version>` (e.g. `neoforge-21.1.259`),
with `"primary": true`. A bare `neoforge` value is rejected.

## Resolving Modrinth projects to CurseForge IDs

Prefer exact byte identity over name matching:

1. **Native lock entries** already carry `project_id`/`file_id` — use them verbatim.
2. **SHA-1 match**: fetch candidate CurseForge projects' file lists and match the
   lock entry's `sha1`. This is exact and the only self-verifying method.
3. **Filename match inside a confirmed project** where SHA-1 matching found no
   file. Then download the file and compare *entry contents*, not archive bytes:
   CurseForge and Modrinth re-zip the same build, so SHA-1 differs while every
   entry's content is identical. Compare the entry-name set and per-entry bytes.
4. **Search by name** anyway and re-verify — some titles rank badly and a greedy
   search returns unrelated projects (e.g. searching "Amendments" returned
   "Rethinking Ores" first). Never accept a name match without a file-level check.

Slug lookups (`api.cfwidget.com/minecraft/mc-mods/<slug>`) are a fast way to get a
project id, but a wrong slug silently 404s; always confirm the returned `title`.

Public CurseForge v1 API access may be refused (`403 API Key missing or invalid`)
when the configured token is a legacy site-scoped token. Read-only mirrors such as
`api.curse.tools/v1/cf/...` expose `mods/search`, `mods/{id}` and `mods/{id}/files`
without auth; `mods/fingerprints` (POST) may be absent. Do not treat a token as
working just because an MCP wrapper returns data — verify the exact endpoint.

## Submission eligibility rules

If a mod is on CurseForge, it **must** be referenced from `manifest.json`. It may
not be bundled into `overrides/mods`.

A mod may ship in `overrides/mods` **only** if:

- it has **no** CurseForge project at all, and
- it appears on the official approved non-CurseForge allowlist
  (`docs.google.com/spreadsheets/d/176Wv-PZUo9hFxy6oC6N8tWdquBLPRtSuLbNK-r0_byM`).

The allowlist's own header states: "If a mod has a project on CurseForge, it does
NOT belong here." This makes an **archived CurseForge project with zero files a
trap** — the mod is simultaneously unavailable on CurseForge and ineligible for
the allowlist route. Check the project's file count and `status`, not just whether
an id exists.

The description must list and credit every non-CurseForge mod used.

## Converting a scene/camera mod that cannot ship

When a mod with no CurseForge path powers command-driven features, build a
**vanilla equivalent into a separate overlay directory** and leave the original
files untouched:

- emit a per-scene conversion report (count of lines removed/extracted);
- assert **zero** references to the removed mod remain anywhere in the final archive;
- never silently drop story beats — map each removed effect to the nearest vanilla
  primitive (titles/subtitles for narration, `playsound` for audio, `tp` for view);
- state plainly what is **not** reproducible (colour fade overlays, free camera rigs);
- build **two variants**: a submittable one, and a clearly named
  `...-NOT-SUBMITTABLE.zip` reference. The unsound one must never be uploaded.

## Fail-closed artifact gate

Write a verifier that exits non-zero unless all of these hold:

1. exactly one submittable artifact exists;
2. `manifest.json` is at the root and parses;
3. `manifestType == minecraftModpack`, `overrides == "overrides"`;
4. `minecraft.version` and `modLoaders` match the pinned cell;
5. every file entry has **positive** `projectID` and `fileID`;
6. the manifest's `(projectID, fileID)` set **exactly equals** the resolved set —
   report missing and extra separately;
7. no CurseForge-present mod appears under `overrides/mods/`;
8. every `overrides/mods/` entry is on the allowlist;
9. no reference to a removed mod survives in any text entry;
10. expected quest chapters and function counts are present.

## Pitfalls

- **Do not key a dependency resolver by version id.** A required dependency that
  names a project but no version will pull the newest build *in addition to* an
  explicitly pinned one, producing two versions of one mod — a loader-level
  conflict. Key by project id, prefer explicit pins over newest-guess, and add a
  final per-project dedupe. Re-check the lock entry count after every rebuild;
  a count that grew is a defect signal, not progress.
- **Rebuilding can change the artifact hash through upstream drift.** Re-resolving
  from live APIs is not reproducible. Diff the lock after every build and treat
  any change as a finding to investigate, never as a pass.
- A multi-page file listing silently truncates at 50/page; page until a short
  page, or a match will be missed for projects with hundreds of files.
- **A disposable runtime gate often reports a pack failure that is really a
  harness fault.** Before blaming the pack: confirm the target port is free (a
  leftover server from an earlier run fails to bind and is indistinguishable from
  a pack boot failure), and make readiness the pass condition rather than the mere
  presence of ERROR lines. Mods routinely log recoverable ERRORs and benign
  `ClassNotFoundException` warnings from mixins targeting absent mods.
- Stage the runtime to match the artifact exactly. A packaged runtime copied for
  the gate still contains mods the artifact deliberately omits; if they are not
  removed, the gate proves nothing about what ships.
- Prove the log's error detector fires before trusting a clean log. Feed it
  synthetic bad-command lines as a negative control; "zero errors" is meaningless
  if the pattern can never match.
- An owner's "main priority" statement is a requirement, not an authorization to
  publish. Conversion, gating and upload are separate effects.

## Verification checklist

- [ ] exact Minecraft/loader/Java cell pinned;
- [ ] every lock entry has a disposition (manifest / allowlisted / blocked);
- [ ] resolution preferred byte-identity over naming;
- [ ] archived-or-empty CurseForge projects treated as unavailable;
- [ ] artifact gate passes and writes machine-readable evidence;
- [ ] submittable and non-submittable variants clearly named and separated;
- [ ] `EFFECTS=NOT_PERFORMED` unless upload is separately authorized.
