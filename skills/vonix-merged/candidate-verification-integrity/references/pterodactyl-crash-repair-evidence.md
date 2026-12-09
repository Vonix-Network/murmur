# Pterodactyl crash-repair evidence lessons

Use this reference when a changed Minecraft server artifact crosses from candidate verification into live Pterodactyl state. It complements, rather than replaces, the exact-candidate and independent-verifier rules in the parent skill.

## Reusable closure

1. Pin one server/panel/runtime tuple and the exact allowed effect paths before reading protected logs or mutating files.
2. Collect complete logs through a bounded local stream/hash/parser. Return only sanitized sizes, hashes, readiness markers, and allowlisted target/residual counts. A model-visible log preview can truncate before the boot marker; `UNKNOWN` requires a fresh local scan, not interpretation of the preview.
3. Classify the first fatal boundary: loader/mod construction, dedicated-server client-only class, dependency/metadata, world/data, watchdog/JVM, or control-plane. Keep unrelated warnings as scoped residuals.
4. Keep pack-release identity and component-hotfix identity separate. Require authoritative project/file/version metadata, MC/loader/Java bounds, ZIP/mod metadata integrity, and exact SHA-1/SHA-256.
5. Prove the exact packaged artifact in an isolated fresh-world boot with a spare port and no player data/databases/permissions. Require target discovery, `Done (` or equivalent readiness, target-error absence, and clean shutdown.
6. Preserve and independently hash rollback before upload. Re-list and stream-hash the remote candidate and rollback. Never delete a whole `mods/` or `config/` tree for a one-JAR failure.
7. Require two fresh live status/log observations separated by a recorded interval (default 30 seconds). `running`, accepted power, worker exit 0, or sender success is not health/acceptance.
8. Freeze the final manifest and reports before exact independent Sol review. Record invocation, provider/model route, transcript identity, and durable verdict. Empty, partial, cancelled, wrong-route, or missing results are `no verdict`.
9. Treat official Discord/Venary publication as a separate effect: verify HTTP transport and authenticated channel-history content/read-back before claiming delivery.

## Delegation lesson

A Grok candidate worker is optional research. A clean process exit with a cancelled/progress-only envelope is not a candidate packet. Inspect the exact lineage and workspace, resume the same lineage when useful, and never promote worker prose or transport status into acceptance.

## Evidence schema additions

For this branch, a durable verifier packet should include:

```json
{
  "live": {"ready": true, "observations": 2, "interval_seconds": 30, "target_errors": 0},
  "independent": {"model": "<exact locked ID>", "route_proof": "<invocation and transcript/header>", "verdict": "<complete durable verdict>"},
  "residuals": [{"id": "<finding>", "blocks_target_fix": false}]
}
```

Historical incident claims should point to a retained evidence packet and be labeled historical; those files are not current live state or runtime dependencies.
