<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Pitfalls learned

- Process-local in-flight maps do not protect a second service process or a restart. Use a database lease and fence the write, not just an in-memory map.
- A lease without an expiry recovery path turns a crashed process into a permanent block; expiry must produce `unknown`/reconcile-required, not an automatic retry.
- A webhook create can succeed before DB storage fails. Clean up only a webhook created by this operation, and do not delete a webhook that a successor has already stored or is actively provisioning.
- `WebhookClient.send` errors may contain request details; persist/log stable code/status summaries, never raw webhook errors.
- A clean test/build result does not authorize deployment. On a dirty live tree, enumerate inherited changes and preserve a rollback packet; obtain owner approval for the exact pinned delta before restart or migration.

# Voice attendance: who was in a VC, and what the evidence can prove

Answers "who joined me in voice while I was away" / "was anyone in that channel".
The hard rule: **Venary persists voice as XP state, not as a join log.** Everything
below reconstructs attendance from that state, and the report must carry the
reconstruction's limits.
