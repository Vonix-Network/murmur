<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Complete ticket-feature review before SOL

After the owner-authorized deployment and parent verification, inventory the complete existing surface before dispatching SOL. Include the Discord panel/buttons/forms/routing/channel permissions/opening snapshot/claim/close/reopen/transcript/delete/recreate paths; gateway capture/startup backfill/periodic reconciliation/manual sync/idempotency/unknown delivery; admin API permissions and routes; encrypted webhook identity/leases/fencing; Socket.IO authorization/fan-out; public Venary ownership-scoped API; Velt MCP ticket tools; admin UI; migrations/indexes/audit/rate limits/retention/observability/backup implications.

Freeze a review packet with:

- exact candidate/deployment identity;
- every relevant source file, including site API, MCP tools, bot wrapper, realtime, admin UI/types, and all ticket migrations;
- parent feature inventory;
- redacted live evidence: service state, migration probe, DB integrity, public asset verification, Discord permission probe, and webhook read probe;
- explicit effect boundaries: no token values, no synthetic messages, no extra production writes.

Ask exact read-only `openai/gpt-5.6-sol` through `routera_codex` to classify every area as `IMPLEMENTED`, `PARTIAL`, `MISSING`, or `RUNTIME_UNVERIFIED`. Require ranked P0-P3 recommendations with category, rationale, dependencies, and a `required_for_current_delivery` flag. Require explicit separation of correctness/security blockers, product improvements, and missing runtime proof. A static acceptance verdict is not a feature-completeness review.
