# Static Home status-refresh candidate gates

Use this reference when a Vonix Home/Astro candidate changes how Minecraft server status is fetched or rendered across the header/nav, Worlds browser, Status page, or homepage counts.

## Failure signature and root-cause test

The regression signature is a page that renders server membership only after waiting for every per-world status request. The Venary pinger can spend multiple seconds in native TCP timeout and then walk sequential fallback providers; awaiting `Promise.all` across those calls makes one slow world delay the entire UI. Confirm the data path before editing:

- Home consumers call `loadStatuses` directly and await it before painting counts/rows.
- The backend already exposes a public persisted latest-check route such as `/minecraft/servers/status/recent`.
- Source and compiled `dist/_astro` assets lack the recent-status consumer or bounded live timeout.
- Direct route probes return a valid status payload independently of slow live probes.

Do not assume a backend regression when the persisted route is healthy and the Home consumers are the blocking layer.

## Reusable implementation pattern

1. Normalize the recent route in the single API client, retaining `checked_at` and rejecting malformed player counts instead of turning them into zero.
2. Cache the server registry and recent-status response briefly, and deduplicate in-flight requests so the header and page island share one fetch.
3. Start live per-world probes concurrently, pass an `AbortController`, and bound each request (the established Home repair used 2.5 seconds). Retain successful live results; use recent data only when it is fresh (the established age ceiling was five minutes) and live has not already resolved that world.
4. Expose one shared snapshot helper that emits partial updates. A recent snapshot may paint first; later live results replace it. Unknown/error values must remain distinguishable from a verified offline result.
5. Apply the helper to every named surface. Updating only the nav/header leaves Worlds or Status slow and recreates the regression through another consumer.
6. Render the server registry independently of status and uptime history. History is optional/background work and must not gate the first usable board.

## Parent-owned gates

For a static Home candidate, run and record:

- exact canonical root, branch/HEAD, dirty-tree status, rollback anchor, and allowlisted changed paths;
- `git diff --check`;
- `PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run typecheck`;
- `PATH=/root/.nvm/versions/node/v22.22.2/bin:$PATH npm run build`;
- compiled-asset checks proving the recent endpoint, bounded live timeout, shared snapshot symbols/aliases, and the intended `WorldBrowser`, `StatusOps`, `NexusPulse`, and homepage outputs are present;
- `dist/sw.js` matches the source service-worker version after a page-script/HTML behavior change;
- fresh public probes for `/minecraft/servers` and `/minecraft/servers/status/recent`, including HTTP status, timing, payload shape, and checked-at freshness;
- read-back SHA-256 manifest for source files and the generated `dist` tree.

A successful build is not deployed proof. After acceptance, deployment/public cutover remains a separately authorized effect and requires exact live HTML/asset read-back. If the verifier route or candidate identity changes, freeze a successor and rerun affected gates.

## Cache and reporting pitfalls

- Bumping only a hashed client asset is insufficient when the behavior also lives in an inline page script; bump the service-worker version and rebuild.
- Do not report “live” when the UI is showing persisted recent checks; expose a recent/checking state or equivalent provenance.
- Do not claim the backend was changed merely because the backend route participates in the fix; record backend inspection separately from backend mutation.
- Keep endpoint payloads and reports sanitized; never include protected configuration, credentials, or raw secret-bearing headers.
