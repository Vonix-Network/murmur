# Existing beta release overlay and cutover

Use this reference when a preview hostname already has a dedicated systemd service, loopback listener, vhost, and immutable release tree, and the new candidate changes only a bounded set of UI/static paths.

## Safe staging pattern

1. Reconfirm the exact current symlink target, accepted candidate manifest, service unit, listener, vhost identity, and owner effect scope.
2. Create a unique successor release from the current immutable beta release so unchanged server/runtime behavior remains identical.
3. Overlay only the candidate manifest's exact paths. Do not use a broad source-tree copy or an unbounded directory sync.
4. Do not copy mutable database, session, upload, or log state from `/var/lib`, `/var/log`, external mounts, or other runtime-owned paths. If a release-relative config file is required by the existing service, preserve it only as an opaque byte-for-byte runtime input and verify equality by metadata/hash without printing its contents.
5. Preserve the prior release as rollback. Back up the exact active vhost even when it will not be edited.
6. Record a staged manifest containing the candidate identity, overlay count, expected/staged hashes, release root, runtime-state handling, and rollback target.

## Activation sequence

- Require the current pointer to equal the expected prior release before mutation.
- Create a successor symlink beside `current`, replace `current` atomically with `mv -T`, and read back the resolved target immediately.
- If vhost/upstream configuration is unchanged, run `nginx -t` and do not reload nginx.
- Restart only the named preview service after the pointer read-back. Verify active/running, exit status, stable restart count, a new main PID, the process cwd resolving to the successor release, and the loopback listener.
- If activation or readiness fails, retain both releases and perform the separately authorized reverse-pointer rollback; never delete the failed candidate during diagnosis.

## Edge verification

Run both origin host-header probes and public HTTPS probes. Compare representative public asset bytes/hashes against the active release, not merely HTML status. Check Console/root markers, primary route aliases, health/API/auth containment, noindex and security headers, dotfile/backup denial, and one unavailable route. Use a browser-like user agent when the edge challenges automation, and classify Cloudflare status separately from origin status.

A client router route can exist while a direct HTTP deep link remains a server-contract 404. Treat that as a route-contract residual, not proof that the fragment is missing: verify the fragment file in the active release, compare it with the candidate hash, record the residual, and do not silently expand a switch-only deployment to repair unrelated server routing.

## Browser residual classification

Keep browser request failures visible in the evidence rather than dropping them from the report. Third-party analytics blocked by the site's CSP is an infrastructure/telemetry residual, not an application page error. `ERR_ABORTED` for arrival media can be expected when a test intentionally navigates away or tears down the page; classify it as benign only when the candidate page has no `pageerror`, the expected candidate JS/CSS responses are `200`, and the abort coincides with the controlled navigation/teardown. An unexplained media abort on the settled arrival screen remains a candidate defect. The closeout result should distinguish `page_errors`, candidate-resource failures, third-party/CSP noise, and controlled teardown aborts.

## Durable record synchronization

After the final origin, edge, service, and browser read-back, reconcile the durable deployment record. Replace transient activation status with a terminal verified status, attach the exact browser-evidence path and viewport/route matrix, and retain the original activation timestamp, active release, rollback target, vhost/reload disposition, and residual classifications. A public browser pass does not erase reported CSP or teardown residuals, and a record update does not authorize any additional effect.

## Closeout requirements

Record the exact owner authority, candidate/pin/manifest hashes, active and rollback releases, service/PID/listener state, vhost hash and reload disposition, public route/asset evidence, production-isolation readback, browser availability, and all residuals. Keep preview publication, candidate acceptance, visual acceptance, and production promotion as separate states.