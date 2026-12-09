# MCASelector terrain-update world trim (InhabitedTime threshold)

Use this for player-safe Minecraft terrain refreshes where the operator wants to keep only chunks with meaningful player presence and regenerate the rest after an update.

## Canonical pattern

1. **Confirm server is offline before replacing `/world`.** Read-only inspection is fine while offline; do not start until the trimmed world is deployed and verified.
2. **Preserve the original world archive on the Pterodactyl server root.** If a panel backup/archive already exists, rename it to an operator-friendly rollback name, e.g. `6.5updatebackup.tar.gz`, before replacing `/world`. Verify the renamed file is present and has the expected byte size.
3. **Prefer streaming the existing archive over mirroring 80k small files.** If the root has `archive-*.tar.gz`, fetch a signed download URL and stream-extract only `world/` locally:
   ```bash
   curl -fL "$SIGNED_URL" | tar -xzf - -C /workdir world
   ```
   This is much faster than recursive per-file signed downloads.
4. **Use MCASelector CLI with a deletion query for chunks below the keep threshold.** For “keep chunks users have been in for >= 1 hour”, delete the inverse:
   ```bash
   java -jar mcaselector-2.8.jar --mode delete \
     --world /workdir/world \
     --query 'InhabitedTime < "1 hour"' \
     --process-threads 4 --write-threads 2
   ```
   MCASelector docs define `InhabitedTime` as ticks players have spent in a chunk; duration strings like `"1 hour"` are accepted.
5. **Run every dimension root.** Include `/world`, `/world/DIM-1`, `/world/DIM1`, and every custom dimension under `/world/dimensions/<namespace>/<dimension>` that has a `region/` folder.
6. **Package and upload the trimmed world.** Upload a compressed `world` tarball to the server root via signed upload URL, delete the old `/world`, decompress the trimmed archive on the server, then delete the temporary upload tarball. Keeping the rollback tarball on the server root is the safety gate.
7. **Start only after verifying `/world` extracted and the rollback tarball remains.** Watch boot to `Done (...)!`, check player count, and scan latest log for crash/fatal errors.

## Verification pitfalls

### MCASelector selection output can be misleading after deletion

After a delete pass, running `--mode select --query 'InhabitedTime < "1 hour"'` may produce large selection CSVs because selection files can include empty/deleted chunk slots in region files. A large CSV alone does **not** prove present chunks below the threshold remain.

For post-trim verification, inspect **present chunks only** by reading MCA location headers and then the chunk NBT `InhabitedTime` field. Report:
- present chunk count per dimension,
- chunks with `InhabitedTime < threshold`,
- min/max inhabited time among present chunks,
- empty/zero-length region-file anomalies separately.

If present chunks below the threshold remain in a dimension, do not hand-wave it away. Either rerun MCASelector delete directly for that dimension using the query form, or ask the operator whether to proceed with the known exception.

### `--selection` vs direct `--query` delete

The robust deletion form is direct query delete:
```bash
java -jar mcaselector.jar --mode delete --world "$DIM" --query 'InhabitedTime < "1 hour"'
```
A select-then-delete workflow is useful for summaries/counts, but if verification finds leftovers, rerun the direct query delete for that dimension before packaging.

## Concise status format

For operator updates, lead with: backup path/size, local/remote trimmed size, deleted criterion, whether any present chunks under threshold remain, server state, and boot result. Avoid long theory unless the operator asks why the size changed.
