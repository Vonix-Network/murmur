<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Verification gates

- Unit-test identity sanitization, avatar fallback, no-mention payloads, AES-GCM round trip/tamper rejection, correlation matching, lease contention/expiry, and fenced upsert denial for stale owners.
- Run full tests, admin production build, scoped lint, syntax/module-load checks, and `git diff --check`.
- Review the exact immutable candidate source hashes with an independent read-only verifier. A worker summary or route probe is not acceptance; incomplete review output is no verdict.
- Verify live only after explicit owner effect authority: migration application, service restart, webhook creation/reuse count, no plaintext token in DB/API/logs, a real admin reply in a disposable/authorized ticket, Socket.IO/dashboard receipt, and Discord-vs-ledger reconciliation.
