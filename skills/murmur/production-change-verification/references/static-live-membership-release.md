# Static live-registry release recipe

Use this for an enterprise public static site whose visible records are managed by an authoritative admin/backend registry.

## Contract

- The live API is the only source of record membership and admin-controlled fields.
- A successful live response owns membership, including `[]`.
- Build-time artifacts may contain enrichment only, keyed by stable live IDs. They must not emit a `servers` registry, create rows, retain deleted rows, or serve as a membership fallback.
- Fetch optional enrichment only after live membership succeeds; merge it by live ID. Enrichment failure must not hide or invent live rows.
- API failure fails closed with an explicit unavailable state unless a separate, explicit availability/SLO fallback policy has been pinned and labeled. Do not silently show stale registry data.
- After replacing membership, clear all timers, polling-ID sets, and status state. Guard async status writes with a generation/epoch so removed IDs cannot write state after replacement.

## Safe client sequence

1. Fetch the authoritative registry through one normalized API client.
2. Validate/normalize the response; render only the successful result. `[]` becomes the empty state.
3. Clear prior polling state before starting status polling for the current live IDs.
4. Optionally fetch a media/enrichment artifact and merge only `mediaById[String(live.id)]` values.
5. On registry failure, clear rows and show a retryable unavailable state.
6. Keep admin-controlled fields (name, address, port, hide flags, version, links, description) sourced from the live response.

## Deterministic negative cases

- Live `[keep]` with any historical `stale` row → `[keep]`; stale must not render or be polled.
- Live `[]` → `[]`; no historical row survives.
- Live `[keep, new]` → `[keep, new]`; new appears with minimal/default media.
- Media request failure after live success → live rows remain, with default media.
- Live request failure → empty/error state; no historical registry rows survive.
- Media artifact keys not present in the live ID set → ignore and flag as an artifact-generation defect.

## Release gates

- Compare live API IDs with enrichment IDs; require enrichment IDs to be a subset of live IDs, ideally equal for expected targets.
- Scan source and generated HTML/JS/JSON for removed names, stale hard-coded counts, mock named servers, old endpoint references, and a `servers` key in media-only artifacts.
- Verify the service-worker version in both `public/` and generated `dist/` whenever structural HTML or stale rendered data could be cached.
- Build from the repository's supported Node path and run its postbuild permission step.
- Probe representative and, where practical, every live status/history endpoint; normalize both flat (`players_online`) and nested (`players.online`) response shapes.
- Open the public route in a fresh browser context and wait for hydration. Confirm the rendered row count/names and observed API requests; source/HTTP checks do not prove island state.
- Create a timestamped, mode-preserving rollback copy before activation. Verify the backup path and at least the changed route/artifact files.
- Verify live HTTP status, content type, security/cache headers, and the live browser route after activation.

## Pin and verifier handling

- Treat a worker report as candidate evidence, never acceptance.
- If the independent verifier times out or is orphaned, retry once with a compact bounded read-only brief. If it still cannot finish, acceptance is blocked.
- If a verifier reports a pin mismatch, recompute the prescribed canonical digest locally from the pin with the top-level digest field omitted before escalating. Do not trust a copied expected digest or worker claim.

## Vonix-specific artifact shape

For `/var/www/VonixNetworkHome-v13-work`, the preferred build artifact is `/data/server-media.json` with top-level keys `generated_at` and `mediaById`; it must not contain a `servers` array. The browser should fetch `https://api.vonix.network/minecraft/servers` via `mc.servers()` before fetching the optional media artifact. The old `/data/servers-with-media.json` full-record endpoint is retired.
