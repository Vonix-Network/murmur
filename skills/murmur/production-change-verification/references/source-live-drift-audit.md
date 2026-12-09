# Source/live drift audit

Use this recipe when a service may be running an older snapshot or when the owner asks whether updates from several sessions disappeared.

## Procedure

1. **Pin the scope and records.** Identify the canonical service root, systemd unit, project profile, database, static root, and time window. Reopen the project `MANIFEST`, `STATUS`, `HANDOFF`, acceptance ledger, candidate pins, deployment/effect records, and rollback records. Build the feature list from records, not from filenames alone.
2. **Normalize record state.** Collapse superseded records into their successor; keep blocked, source-only, accepted-pre-effect, deployed, and effect-not-performed states distinct. Never count an unperformed candidate as a removed live feature.
3. **Inventory the live execution path.** Read `systemctl show <unit> -p ActiveState -p SubState -p MainPID -p ExecMainStartTimestamp -p ExecMainStatus -p NRestarts -p WorkingDirectory -p ExecStart`, resolve the PID command line/cwd, and inspect `git status --short`. If the unit runs from a dirty editable tree, record the complete dirty boundary before attributing any source to the live process.
4. **Compare exact candidate paths.** Recompute current hashes with `sha256sum` and compare them to the exact pin/manifest paths. When a hash differs, search successor/supersession records and inspect the bounded diff before classifying it as drift or removal. Compare static `dist` files separately from backend source.
5. **Discover schema from SQL first.** Read each relevant migration file, extract the actual table/column/index names, then query `information_schema` and safe aggregate counts. Use counts, statuses, revision IDs, timestamps, and enabled flags; do not select applicant answer text, credential fields, or other protected payloads. A failed guessed table query is only an invalid probe.
6. **Prove runtime/static activation.** Probe health/readiness, feature routes, protected-route negative behavior, static bundle hashes, and feature-specific startup markers. Process-active or HTTP 200 alone is insufficient; bind the marker and route to the fresh PID or exact active artifact where possible.
7. **Classify conservatively.** Use exactly one primary state:
   - `PRESENT_LIVE`: source/artifact, schema/data shape, and runtime/static evidence align.
   - `SOURCE_PRESENT_NOT_PROVEN_LIVE`: source exists, but no candidate-specific runtime/static proof.
   - `DB_PRESENT_NO_SOURCE`: schema/data exists while the corresponding code path is absent.
   - `DISABLED_NOT_REMOVED`: code/schema/route exists but a feature flag, credential, or explicit configuration keeps it inactive.
   - `MISSING_OR_REVERTED`: required accepted path or schema is absent and no successor explains the absence.
   - `NOT_DEPLOYED_BY_RECORD`: acceptance exists but its effect record explicitly says no deployment/activation; retain this label even when later unrecorded runtime evidence is suggestive.
8. **Cross-check and report.** Have an independent read-only verifier repeat the matrix from the pinned records, not from the first review's conclusions. Report disposition, feature matrix, exact evidence paths, changed/dirty boundary, live effects (if any), blockers, and owner actions. Do not repair during the audit unless separately authorized; a drift finding and a restoration candidate are different work products.

## Safe probe skeleton

```bash
ROOT=/var/www/<service>
UNIT=<service>.service

systemctl show "$UNIT" \
  -p ActiveState -p SubState -p MainPID -p ExecMainStartTimestamp \
  -p ExecMainStatus -p NRestarts -p WorkingDirectory -p ExecStart

systemctl cat "$UNIT" | grep -E '^(ExecStart|WorkingDirectory|EnvironmentFile|User|Group)='
sha256sum "$ROOT/path/to/feature.js" "$ROOT/path/to/test.js"
git -C "$ROOT" status --short
curl -sS -D - http://127.0.0.1:<port>/health -o /tmp/health.body
```

For PostgreSQL, discover names without protected payloads:

```sql
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name = ANY(:known_names)
ORDER BY table_name;

SELECT column_name
FROM information_schema.columns
WHERE table_schema = 'public' AND table_name = :table_name
ORDER BY ordinal_position;

SELECT status, COUNT(*)
FROM public.<discovered_table>
GROUP BY status
ORDER BY status;
```

Do not copy the placeholder SQL parameters literally into `psql`; bind or safely construct a fixed allowlist in the probe. Keep secret-bearing configuration opaque and redact response bodies that could contain tenant, applicant, or credential data.

## Common false conclusions

- A source hash mismatch means removal. It may be a valid successor, a later feature extension, or an accepted candidate superseding the inspected record.
- A source-only record means the code is absent. It means that record did not perform activation; later source/runtime evidence must be classified separately.
- A migration filename predicts its table name. Read the SQL; feature names and table names routinely diverge.
- A table-query error means the feature was removed. It may be a guessed table name or a schema-specific naming difference.
- `active/running`, a port listener, or a health `200` proves every feature is live. It proves only service/process/readiness for that layer.
- A stale handoff PID is current state. Re-read systemd and the fresh process after every authorized restart.
- A full dirty tree is a single candidate. Enumerate status and preserve unrelated paths; whole-tree restart authority must be explicit.
