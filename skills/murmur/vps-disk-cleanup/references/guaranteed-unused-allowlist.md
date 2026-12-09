# Guaranteed-unused allowlist

Use when the owner asks for guaranteed unused / inactive / uneeded paths, or later says to delete that exact list.

## Pin live, then pin the unpublished successor

1. Resolve nginx `root` / `current` and systemd `WorkingDirectory` / `ExecStart`.
2. Hash the live artifact (`index.html` SHA-256 plus a sorted `(relpath, size, sha256)` tree digest).
3. Compare sibling `.dist-publish-*`, `/var/tmp/<product>-*` candidate trees, and dated backups to that digest.
4. IF a sibling hash is newer and different, THEN classify it **UNPUBLISHED SUCCESSOR / HELD**, not unused.

Served live can be an older cutover while a newer candidate sits unpublished. "Don't delete the latest version" means both.

## Test-server and disposable-runtime sweeps (Minecraft/JVM and similar)

A directory of old test servers is a mixed set, not uniformly stale. Before
offering any of it as unused:

- **Timestamp the whole set, not the sample.** `find <root> -maxdepth 2 -type d -mmin -720`
  (or `ls -ldt`) across every candidate. A run can be touched in the last few
  hours and still carry an old-looking project prefix.
- **Mark any run with recent writes as HOT and exclude it** even when its name
  says a superseded version. Treat both the tree and its sibling scratch as
  protected — the same rule as "respect protected/hot work absolutely".
- **Prefer a broad glob over a name-prefix sweep.** `<root>/*iob*`-style prefix
  filters miss runs whose names do not carry the prefix (`hiddenworld-test-*`,
  `<pack>-runtime`, `*-framework-*`). Enumerate the parent and filter by content
  markers instead, so the candidate list is complete before it is ranked.
- **Content markers decide what a run is**: a populated `mods/` plus a `world/`
  means a real bootable instance with world state; a build/lib tree with no
  `mods/` or `world/` is a build workspace. Classify on markers, not on the
  directory name.
- **Superseded acceptance runs are usually the safe tier, but say so per path.**
  Report the exact path list in two groups — clearly superseded vs. held-for-owner
  — rather than one blanket "old test servers" tier.
- **Duplicate archives are common and separately reclaimable.** The same pack
  archive frequently exists both loose at the root and inside a dated run
  directory; check the loose archive before treating the directory as the only
  copy, and verify byte identity rather than matching filenames.

## Name suffixes are not identity

A directory ending in today's token (`…-20260818k`) can be:

- today's live preview candidate, or
- an older unrelated tree (example: a July Rust `target/` that inherited the same suffix, with `src/` touched later).

IF basename token, dir mtime, and contents role disagree, THEN classify **UNKNOWN** and keep it off the unused list.

## Unused gate (all required)

- not LIVE, HOT, UNPUBLISHED SUCCESSOR, MOVE-CANDIDATE, or UNKNOWN
- no process cwd and no open FDs under the path
- not a named rollback handle (`/var/backups/<product>`, `current`, latest known-good)
- regenerable caches only if idle and not backing an in-place-run service

## Allowlist hygiene

- Write paths from raw file bytes (`open()` / `cat`). Do not parse `read_file` `N|path` line numbers as paths.
- Recheck cwd / FD / protected existence immediately before delete.
- Delete only the pinned absolute-path allowlist. No globs.
- Afterward: every allowlist path absent, every held/live path still present with the same live target, services unchanged, actual `df` before/after delta.

## Owner report

Send the unused allowlist plus the live/successor pin. Do not re-dump MOVE/UNKNOWN trees unless the owner asks for the next pass.
