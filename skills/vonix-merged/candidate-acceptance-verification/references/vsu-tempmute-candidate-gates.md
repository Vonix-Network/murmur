# VSU temporary-mute candidate gate

Use this reference when a Vonix Server Utilities `/tempmute` report requires a candidate fix and exact release evidence.

## Live diagnosis

Bind the exact Pterodactyl server, Minecraft version/loader, installed JAR filename, size/hash, and live configuration. Collect the exact command, duration, issuer permission/UUID, target UUID/name, timestamp, command feedback, and observed chat result. Without those observations, the live diagnosis is inconclusive; do not select a root cause from source inspection alone.

Forge builds may shade only the SLF4J API and fall back to a no-op logger. Missing VSU log lines therefore do not prove the mod failed to load. Confirm loading with artifact metadata, startup readiness, command registration, and read-back behavior.

## Static invariants for the fix

- Apply optimistic in-memory enforcement before the asynchronous SQLite insert.
- Serialize cache hydration with mutations and preserve pending inserts that are absent from the hydration snapshot.
- Use a per-UUID pending-operation count plus a persisted-active marker. A failed insert removes exactly one pending operation; it must not clear another pending or persisted mute.
- Successful persistence must reassert the UUID in the enforcement cache, protecting mute/unmute/expiry queue ordering.
- Keep `gradle.properties`, loader metadata, `VonixServerUtilities.VERSION`, `/vonixsu version`, and any User-Agent value on the same release version.

## Regression gates

A pure common-module `JavaExec` regression test should run from `common:check` in every template. Cover immediate enforcement, duplicate pending operations, failed rollback, persisted-state retention, and explicit removal. Platform `:fabric:build`/`:forge:build` does not necessarily run `common:check`; invoke `:common:check` explicitly and require named PASS output.

## Disposable runtime gate

Use `/tmp`, never production. Boot the exact candidate and verify:

1. `Done (` readiness without fatal/linkage/mixin errors;
2. `/tempmute [<player>] <duration> [<reason>]` command registration;
3. `/vonixsu version` reports the candidate version;
4. an active SQLite `MUTE` row after a command;
5. connected-player chat cancellation and rejection messaging when a player client is available.

RCON command registration and SQLite persistence prove command/storage paths only; they do not prove connected-player chat suppression. Keep that limitation in the blocker report.

## Release pin

Record the source-tree digest, base release commit, changed paths, exact build commands/JDKs, common-test output, runtime read-back, and every distributable artifact hash. Any subsequent source or metadata change creates a successor candidate and invalidates earlier artifact evidence. Deployment and live acceptance remain separate owner-authorized effects.
