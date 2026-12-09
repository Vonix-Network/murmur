# Durable attachment-archive review matrix

Use this reference for read-only reviews of candidates that capture remote attachments before deleting a Discord ticket/channel or other source record.

## Evidence matrix

| Gate | Required evidence | Common false pass |
|---|---|---|
| Candidate identity | Pin path, branch/HEAD, complete scoped path list, per-file SHA-256 and byte sizes, final rehash | Matching HEAD or worker prose without per-file hashes |
| Remote capture | Exact HTTPS host allowlist; no automatic redirects; every `Location` revalidated; bounded redirect count, timeout, content length, streamed bytes, and attachment count | Allowlisting the first URL while following an unrestricted redirect |
| Storage write | Sanitized basename; constrained ticket/message components; root realpath; every parent component checked or opened no-follow; regular-file write with safe creation semantics | `path.join()` plus lexical `startsWith(root)` and a check of only the final filename |
| Ledger state | `stored` means verified durable bytes, not merely a non-null path; retain size/hash/error/attempt metadata | Migration or upsert marks `stored` from `storage_path` alone |
| Normal sync | Message import/listener reaches the same capture function; persistence failures remain visible and affect sync health | Capture is called, but the caller swallows persistence errors and reports fresh sync |
| Close/archive | Close fetches the complete source history, downloads missing remote attachments, records each result, and checks completeness | Only newly inserted rows are checked; existing metadata rows are trusted |
| Destructive cleanup | Immediately before source/channel deletion, revalidate each attachment’s regular-file existence, realpath containment, stored status, expected size, and hash; any failure leaves source and retry state | A precomputed “archive ready” flag based on database metadata |
| Byte routes | Authenticated admin/customer ownership/scope; explicit stored status; realpath containment; no raw path from request | Route is authenticated but uses `storage_path` without realpath verification |
| Projections | HTML/JSON prefer durable authenticated routes; fallback source URLs are explicit, labeled, and policy-approved; legacy/missing IDs still match correctly | `storage_path` makes a projection durable even when status is `missing`, or matching fails and leaks a CDN fallback |
| Migration | Run through the repository’s canonical SQLite/Postgres runner; exercise SQLite translation in memory; inspect Postgres direct-DDL compatibility | Raw SQLite execution of Postgres-style `ADD COLUMN IF NOT EXISTS` |

## Failure cases to probe on paper or with disposable in-memory fixtures

1. A ticket directory or message directory under the attachment root is a symlink to an outside directory before capture.
2. The final attachment path is replaced by a symlink between existence checking and writing.
3. A ledger row has `storage_path` and `capture_status='stored'`, but the file is missing, empty, outside the root after realpath, a directory, or has a mismatching hash.
4. A migration backfills `stored` for legacy non-null paths without checking the filesystem.
5. A remote URL redirects to an IP literal, localhost, a private hostname, a lookalike domain, HTTP, or a non-attachment path.
6. A response omits `Content-Length`, streams beyond the limit, stalls until timeout, or returns an empty body.
7. An existing metadata row causes capture to skip even though its status is failed/missing or its bytes are no longer present.
8. One attachment fails while others succeed: sync must expose the failure, and close must retain the source/channel.
9. A projection has a stored row with a missing/legacy attachment ID: verify durable matching rather than silently falling back to the source URL.

## Reporting rule

Separate these claims:

- “The capture function is invoked.”
- “Bytes were written.”
- “Bytes were verified and remain retrievable.”
- “The source was safely deletable.”

Only the last claim authorizes a destructive cleanup gate, and this review never grants effect authority. A static route or migration probe can establish candidate behavior but cannot prove production storage contents, live CDN behavior, or deployment activation.
