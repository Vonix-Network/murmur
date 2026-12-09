# Hardlink-aware archive verification

Use this reference when a retained build tree is copied as a compressed tar archive before local deletion.

## Why a regular-file listing can fail

Rust and similar build trees frequently contain hardlinked files. Tar stores one data payload and records later paths as hardlink members. Therefore:

- the archive's physical stored bytes can be smaller than the source's logical file-byte total;
- a verifier that counts only tar entries whose mode starts with `-` will undercount paths;
- a source/archive mismatch may be a verifier bug when missing paths are hardlinks.

Do not compare only compressed archive size to `du`, and do not treat a regular-member count as the complete archive inventory.

## Required comparison

1. Build a source manifest of every regular logical file path, including hardlink paths, with `relative_path`, `st_size`, and a deterministic name/size digest.
2. Run `zstd -t --quiet <archive>` and require exit 0.
3. Enumerate tar members with verbose metadata. Count both ordinary regular members and hardlink members. For a hardlink member, normalize the path before `link to ...` and assign its logical size from the source manifest (or resolve the link target and verify the target size).
4. Normalize the archive root prefix (`./` and an optional archived source-directory prefix) before comparing names.
5. Require exact logical path count, logical byte total, and name/size manifest digest. Record physical archive bytes separately.
6. Recheck the exact source path, mount/symlink state, process cwd/open references, and live service paths immediately before source removal.
7. Remove only the exact source allowlist after the verified record is durable. Confirm absence and record `df -B1 /` before/after. Start retention only after this gate.

A compressed-stream integrity pass alone proves transport readability, not source identity. A logical inventory match proves archive-level preservation, not a future restore or live deployment.

## Diagnostic signature

If the archive has fewer regular entries than the source, the missing paths are concentrated under generated build directories, and the byte difference equals duplicate inode-linked bytes, inspect hardlinks before recreating the archive. Confirm with a source walk that counts `st_nlink > 1` paths and sums duplicate logical bytes.

## Evidence hygiene

Keep the failed inventory report as historical evidence, but issue a successor verification record after fixing the verifier. Preserve exact spelling of live deployment paths and read back the canonical path; confusable names such as `tecton` and `tectonic` must never be used interchangeably in protection checks.
