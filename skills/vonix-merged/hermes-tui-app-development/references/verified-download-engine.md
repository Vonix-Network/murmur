# Verified download engine

A transfer is not done when the bytes arrive — it is done when the bytes are
proven to match the source. This is the pattern used for world/backup downloads
and is reusable for any large artifact.

## Gates, in order

1. **Refuse symlink destinations.** `os.Lstat(dest)` and bail if the mode has
   `ModeSymlink`. This closes the "signed URL writes wherever an attacker points"
   hole.
2. **Refuse to clobber by default.** If `dest` exists and overwrite is not set,
   return a typed `ErrDestExists` rather than silently replacing.
3. **Refuse implicit resume.** Only resume when explicitly asked and a `.part`
   file exists.
4. **Honour or reject the Range request.** If you sent `Range: bytes=N-` and the
   server replies `200` instead of `206`, it ignored the range — restart cleanly
   (reset the hash and truncate) rather than appending to a full file.
5. **Cross-check declared size.** If the source manifest has an expected byte
   count and `Content-Length` disagrees, fail before writing.
6. **Cap the artifact.** A hard ceiling (e.g. 64 GiB) catches runaway sizes.
7. **Stream to `.part`, hashing as you go**, in fixed chunks (4 MiB balances
   syscall overhead against memory).
8. **fsync then close** before any promote.
9. **Re-hash from disk and compare to the streaming digest.** A file can be the
   right size and still truncated or corrupted; this is the check that catches
   it. This mirrors the server-side `same_sha256` gate.
10. **Promote atomically:** `os.Rename(part, dest)`. On Windows, remove `dest`
    first because rename fails when the target exists.

## Resume correctness

Seed the hash from the **existing** `.part` bytes before appending, so the final
digest covers the whole file and not just the resumed tail. Without this the
verification passes on a corrupted artifact.

## Concurrency

Serialize or bound-batch transfers (a small worker cap, `<=16`). Report per-item
progress through a callback that is safe for concurrent use. On first failure,
stop dispatching new items unless the caller asked to continue — but still return
one result per input item so the count reconciles.

## Error classes to define and test

- destination exists (and overwrite allowed vs refused)
- transferred size mismatch
- digest mismatch (expected digest supplied)
- stream-vs-disk digest disagreement
- non-HTTP(S) URL rejected
- symlink destination refused
- resume from `.part` produces the full, correct artifact

## Panel-side note

Pterodactyl/Pelican expose a signed download URL from
`GET /api/client/servers/<id>/files/download?file=<path>`; the URL is short-lived
and must be treated as a secret (never logged, never persisted on the job). Fetch
it per transfer, use it once. Streaming the existing archive beats mirroring tens
of thousands of small region files.
