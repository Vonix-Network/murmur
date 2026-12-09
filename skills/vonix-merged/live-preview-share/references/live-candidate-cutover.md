# Live candidate cutover with backend verification

Use this branch when the owner explicitly asks to run a frontend candidate on the real public hostname so they can test it against the real backend. This is an external production effect, even when framed as a preview.

## Preconditions

- Pin the exact candidate artifact path and intended public hostname.
- Verify the candidate locally first: visible title/marker, primary interaction, build output, and source scope.
- Inspect the live vhost and backend origin policy. Do not assume an existing beta hostname is active or TLS-ready.
- Confirm the candidate's API calls use the intended public origin and that the backend accepts that origin via CORS.
- Preserve the current live static tree before any swap; never delete the only rollback copy.

## Safe sequence

1. Run a public read-only backend probe with the exact production origin in the `Origin` header. Require HTTP success, valid expected JSON shape, and `access-control-allow-origin` matching the site origin.
2. Create a timestamped backup of the current live `dist/` and a separate staged copy of the candidate. Keep both paths recorded.
3. Swap the canonical static root atomically or by a short reversible rename sequence. Do not mutate source files when the server serves generated `dist/`.
4. Read back the public hostname, candidate marker/title, security headers, and representative route. Require HTTP 200 before declaring the cutover usable.
5. Use a real browser against the public URL to confirm the interactive homepage and live hydration. Check console errors and exercise the requested tabs/actions; distinguish browser transport success from API data hydration.
6. Keep the rollback tree in place until the owner finishes testing. Rollback is a separate owner-directed effect: restore the saved tree, re-read the public URL, and verify the old marker/hash.

## Failure handling

- If a staging vhost has missing/invalid certificate material or is not actually enabled, do not repair TLS or reload nginx as a workaround. Report that branch blocked and use the explicitly authorized canonical-host cutover or stop.
- If the backend responds but omits the candidate origin from CORS, report backend integration blocked; do not fake data, widen CORS, or silently substitute localhost.
- If the candidate builds but the public URL still serves the old marker, treat CDN/origin read-back as stale and do not claim the candidate is live.
- If the browser tool times out, retain the HTTP/API evidence but mark browser interaction unverified; do not convert DOM or curl-only checks into full user-path acceptance.
- Never delete the old tree until the owner explicitly requests cleanup.

## Evidence to report

Record the candidate path, live root, backup/rollback paths, candidate and prior artifact hashes, public HTTP result, backend HTTP/JSON/CORS result, browser interaction result, and any unavailable gates. Live staging does not equal acceptance, release, or permission for later deployment/publication effects.
