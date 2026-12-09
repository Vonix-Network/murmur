# Full cross-host migration evidence: FTB Architects ↔ Sunlit Cobblemon

Session-specific operational record retained as a troubleshooting reference, not as a claim that future swaps have the same exact state.

## Intended mapping

- FTB Architects source `9d78d4e1` / US24 → former Sunlit host `bb543502` / US26.
- Sunlit Cobblemon source `bb543502` / US26 → former FTB host `9d78d4e1` / US24.

## Safe transfer sequence that worked

1. Flush/save and stop both origins; confirm `offline`.
2. Create origin world archives and leave them on the origin/target servers.
3. Do not use the VPS as a destination when it cannot hold both complete packs plus staging and headroom. Remove only explicitly identified unregistered partial local migration directories; keep staging and source backups.
4. Restage roots, repair missing critical metadata (`unix_args.txt` was nested under the Forge library tree in the Sunlit staging tree), then transfer directly by SFTP to the opposite remote hosts.
5. Rename pre-existing target root entries into timestamped rollback directories before the upload. Keep the named world archives at the target root.
6. Upload by explicit top-level directory/root-file batches. A naive SFTP `put -r /absolute/path/*` batch is not portable: SFTP treats the wildcard as remote syntax and can report `stat ... No such file or directory`. Use `lcd <source>` and `put -r <relative-dir>` / `put <relative-file>`.
7. Interrupted `put -r` transfers can be resumed by rerunning the corrected batch, but the first incomplete active tree must be moved into a failure/rollback directory before retrying.

## Evidence recorded

Staged source totals:

- FTB: mods 331 / 884,062,887 bytes; config 882 / 36,225,755; KubeJS 1,063 / 87,102,503; defaultconfigs 57; datapacks 1,797; world 3,699 / 2,893,651,521; libraries 104 / 166,114,701.
- Sunlit: mods 334 / 676,343,132 bytes; config 994 / 125,660,838; KubeJS 6,505 / 18,836,957; defaultconfigs 32; datapacks 3 / 24,274,656; world 2,552 / 4,649,334,886; libraries 104 / 166,345,246.

The named origin world archives were preserved:

- `FTB-Architects-world-backup-2026-07-19T090108Z.tar.gz`, 958,683,324 bytes.
- `Sunlit-Cobblemon-world-backup-2026-07-19T090113Z.tar.gz`, 3,914,615,258 bytes.

Critical FTB files read back from US26 matched local staging by SHA-256, including the pufferfish mod JAR, Forge universal JAR, ASM/ASM-analysis libraries, `unix_args.txt`, and `user_jvm_args.txt`. The active FTB `/mods` listing had 331 entries.

## Boot result and diagnosis

Sunlit on US24 booted successfully with Forge 47.4.0 / MC 1.20.1, prepared `world`, and reached `Done (8.492s)!`. It was then stopped for safety.

FTB on US26 launched Forge 47.4.20 / MC 1.20.1 but failed during mod construction:

- mod: `pufferfish_unofficial_additions` 2.2.4;
- `AnalyzerException: Error at instruction 280: Insufficient maximum stack size`;
- caused by `IndexOutOfBoundsException: Insufficient maximum stack size`;
- final `Failed to start the minecraft server`.

The local FTB staging log from before deployment reached `Done (1.939s)!`, so the failure was not proven to be a transfer truncation. The deployed critical hashes matched staging. Treat this as a pack/runtime compatibility discrepancy or nondeterministic runtime failure requiring a separate investigation. Do not strip, delete, or downgrade the mod as an automatic “fix”; that would no longer be a faithful migration.

## Acceptance lesson

Migration acceptance has separate gates: complete transfer, launch success, and stable runtime. A `running` API state or a matching `/mods` count is not enough. Read the fresh target log and require intended pack identity, world preparation, `Done (`, and a stable state. If a gate fails, report partial/not accepted and keep rollback/source copies.
