# UI overlay and cache-closure reference

Use this reference when a dedicated beta service already serves an immutable full-stack release and a candidate changes only bounded public UI/test paths.

## Safe overlay pattern

1. Confirm the exact candidate pin/manifest, current `current` symlink, rollback release, vhost, service, loopback port, and owner effect scope.
2. Clone the current immutable release into a unique successor release. Do not copy `/var/lib` or `/var/log` runtime state into the release.
3. Overlay only the manifest's exact candidate paths. Verify candidate/staged byte counts and SHA-256 values, and prove backend/config invariants such as `package.json`, `server/index.js`, and release-relative config remain unchanged.
4. Back up the active vhost even when no config edit is planned. Verify the backup hash equals the active vhost hash.
5. Readability under the service user is a gate; root readability is insufficient.

## Activation and verification

- Run `nginx -t`; if the vhost/upstream is unchanged, do not reload nginx.
- Create the successor symlink beside `current`, replace it atomically with `mv -T`, and read back the resolved path before restarting the named beta service.
- After one authorized restart, verify `active/running`, fresh PID/start time, `NRestarts`, process cwd, and the loopback listener. Do not repeat the restart because an immediate probe raced startup; retry read-only instead.
- Verify origin with the proxy-equivalent `Host` and `X-Forwarded-Proto: https` headers, then verify public HTTPS routes with a browser-like user-agent.
- Compare a candidate-specific public asset's edge SHA-256 to the staged file, not only the HTML status. Normalize HTTP responses to numeric status codes; do not use brittle string suffix checks on status lines with trailing whitespace.
- Check root, health, representative routes, noindex/security headers, dotfile/backup denial, unknown-route behavior, and known direct-link residuals.

## Service-worker classification

Inspect `sw.js` in both active and candidate releases. Record the worker version and exact cache behavior:

- If HTML is not cached but CSS/JavaScript uses stale-while-revalidate, a public `curl` proves origin freshness but not what a returning browser renders on its first load.
- If changed assets are cached and the worker namespace/version is unchanged, do not claim browser cache closure. A beta waiver can permit preview publication after core runtime/edge gates pass, but report the cache limitation explicitly as `PARTIAL`.
- Do not repair the worker in the deployed release. A version bump or cache-policy change is a successor candidate with fresh gates.
- Browser-unavailable environments must report `browser_pid_required` (or the exact current blocker) and must not infer hydration, interaction, or cache upgrade from HTML markers alone.

## Example evidence fields

```text
CANDIDATE: <id + digest>
OVERLAY: <count + exact manifest hash checks>
RUNTIME STATE: <external /var/lib and /var/log paths preserved>
VHOST: <backup hash + nginx -t + reload disposition>
SERVICE: <unit + PID + cwd + listener + restart count>
EDGE: <route matrix + candidate asset hash + headers + containment>
CACHE: <worker version + cache behavior + browser probe status>
ROLLBACK: <previous immutable release>
DISPOSITION: PASS | PARTIAL | BLOCKED
```

A preview published under an owner waiver remains separate from candidate acceptance, visual acceptance, and production release.