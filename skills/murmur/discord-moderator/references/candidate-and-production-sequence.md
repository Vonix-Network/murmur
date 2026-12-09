<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Candidate and production sequence

1. Inspect live migration head, `discord_settings` keys, application module, dashboard route, and dirty-tree ownership.
2. Add an idempotent migration for the four notification columns and default setting. Use `ON CONFLICT (key) DO NOTHING` to avoid silently overwriting an existing operator setting.
3. Run syntax, focused application contract tests, the full backend suite, and the Admin production build. If repository-wide lint scans ignored/generated rollback bundles, lint only edited Admin sources as a separate gate and record the scope.
4. Freeze exact source hashes in a candidate/pin. Independently verify the exact pin read-only. If a verifier reports a pin mismatch after a material fix, create a successor pin; never repair the pinned candidate in place.
5. Apply the migration only through the normal service boot path under separate owner effect authority. Read back the migration head, four columns, setting booleans/channel ID, service state, bot-online logs, and health endpoint.
6. Do not create a fake applicant submission to exercise delivery without explicit disposable-test authority. If no such authority exists, record click-through as intentionally unexercised and do not backfill pre-existing submissions without separate authorization.
