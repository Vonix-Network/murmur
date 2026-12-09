# Operational telemetry UI and live-artifact cutover

Session-derived reference for admin dashboards where a telemetry correction is small in code but material in meaning and deployment identity.

## Failure pattern

A source-level fix can be correct while the public page remains wrong when the deployed fingerprinted bundle was not rebuilt or exchanged. Treat these as separate facts:

- source contains the correction;
- isolated staged artifact contains the correction;
- active local artifact equals the accepted staged artifact;
- public fingerprinted asset serves that active artifact;
- the actual route is reachable and the user-visible marker is present.

Do not collapse them into “the fix is deployed.”

## Data/display contract

For memory/capacity telemetry, keep usage and configured limit retrieval distinct when the usage endpoint does not include the limit. Compute remaining only from valid values. In the UI:

```ts
function formatGigabytes(value?: number | string | null): string {
  if (value == null || (typeof value === 'string' && !value.trim())) return 'Unavailable';
  const n = Number(value);
  if (!Number.isFinite(n) || n < 0) return 'Unavailable';
  return `${(n / (1024 ** 3)).toFixed(1)} GB`;
}
```

When two values are shown, use an explicit semantic label such as `Remaining / Available GB`. Test `null`, empty string, whitespace-only string, non-finite, negative, and valid values. Never allow `Number(null)` or `Number('')` to turn missing telemetry into `0 B` or an apparently healthy zero.

## Successor/review pattern

If the owner corrects a label or display rule after a candidate was pinned, create a successor. Regenerate the source hashes, artifact manifest, and candidate digest; rerun focused/full tests, lint, isolated build, bundle assertions, and diff/effect scans; then obtain one fresh independent read-only verdict for the exact successor.

The verifier brief must define every digest formula, including JSON canonicalization, tuple/list encoding, delimiters, and manifest self-exclusion. If the packet is ambiguous, repair the packet and rerun. A partial transcript, buffered stdout, stderr exploration, or worker self-report is not a verdict. Read the durable structured verdict and preserve its hash.

## Isolated static artifact sequence

1. Record the current live bundle identity and copy the current artifact to a rollback path.
2. Build outside the live document root in a clean temporary stage.
3. Generate a manifest of regular files with relative paths, byte counts, and SHA-256 values; exclude the manifest file itself.
4. Freeze the stage and compare it to the accepted artifact manifest.
5. Atomically exchange the active `dist` with the accepted stage where the filesystem supports it.
6. Restart only the named supervised service if source/runtime activation requires it.
7. Verify service active/running, fresh PID/start time, exit status, restart count, readiness/listener, and startup markers.
8. Fetch each changed public route and the exact fingerprinted asset over normal TLS.
9. Compare the public asset hash to the active local asset when the edge is byte-stable, and compare active/staged manifests.
10. Assert the semantic label and unavailable marker in the served bundle. Preserve rollback copies until owner-authorized cleanup.

A successful shell HTTP `200` proves route reachability only. It does not prove authenticated rendering, live data, control behavior, or visual quality. If browser QA is unavailable, report that limitation explicitly rather than upgrading static checks into visual acceptance.

## Scope boundary

A telemetry-label correction stays display/telemetry-only. Do not add Pterodactyl power, console, file, restart, Minecraft, migration, credential, nginx-configuration, or unrelated control-plane effects merely because the page belongs to an operator console. If a broader redesign is staged but not accepted, deploy only the accepted narrow successor and verify that the active bundle does not contain the unaccepted redesign markers.

## Evidence vocabulary

Use separate records for:

- candidate pin and source/artifact identity;
- parent deterministic gates;
- independent verifier verdict;
- Hermes acceptance;
- owner effect authority;
- activation/read-back;
- rollback target.

This separation prevents a correct local patch, a passing build, or a service restart from being mistaken for accepted and live user-path behavior.
