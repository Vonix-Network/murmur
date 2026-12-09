---
name: evidence-gated-preview-deployment
description: Use for accepted web candidates exposed on preview hosts.
license: MIT
author: Hermes
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/evidence-gated-preview-deployment sha256:35b7c7a59acbf3bf; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Evidence-gated preview deployment

Use this class-level procedure when an owner asks to expose an already accepted web candidate for preview, or explicitly authorizes a preview-only exposure while acceptance is still blocked. A preview is an external effect even when it is not production: acceptance, staging, runtime activation, proxy configuration, and public verification are separate gates. An owner-authorized preview waiver must never be reported as candidate acceptance or treated as authority for production promotion.

## Contract

- Bind the effect to one exact accepted candidate pin, artifact path, hostname, and preview-only scope.
- Never substitute a nearby app, an earlier build, a local dev server, or an existing preview product because the hostname looks similar.
- Preserve production application roots, services, API contracts, DNS, billing, and customer traffic unless separately authorized.
- Keep the previous preview release and proxy configuration rollbackable until the owner explicitly requests cleanup.
- Do not report “deployed” from a copied directory, `nginx -t`, process readiness, or local HTTP alone. Report the public-edge result and unavailable gates separately.

## Canonical source gate

Bind the preview candidate to one canonical project folder and one GitHub lineage before staging. Home, Venary, and Social are separate; a similarly named sibling or historical template is an identity mismatch, not a substitute candidate.

## Ordered workflow

### 1. Preflight the exact effect

Record:

- accepted pin ID and canonical digest;
- candidate source/build/standalone paths and hashes;
- exact preview hostname and whether its DNS/TLS/vhost already exists;
- current preview target and rollback path;
- intended runtime user, loopback port, proxy root, and noindex policy;
- owner-authorized effect boundary and stop conditions.

Inspect live nginx vhosts, enabled links, listeners, systemd units, public DNS resolution, current preview HTTP response, and the production root/service identity. Treat historical runbooks as advisory; current output wins.

If a hostname resolves to a catchall or a different product, stop and make the identity mismatch explicit. Do not call that a preview of the requested candidate. An existing `preview` vhost may belong to another project and may be a static Astro/HTML site; hostname similarity is not artifact identity.

### 2. Verify candidate identity before staging

Re-read the exact pin and recompute its digest using the declared recipe. Confirm every declared manifest/artifact hash and the live source path set. For dirty-tree candidates, bind tracked and untracked files; never use only `git diff` as identity.

For Next standalone candidates, verify at minimum:

- `.next/BUILD_ID` exists;
- `server.js`, `.next`, `public`, and required runtime dependencies are present;
- the standalone runtime is derived from the accepted build, not merely from the source tree;
- a disposable local server can return the candidate marker/title and representative routes before proxy activation;
- if `.next/standalone` contains a symlinked `node_modules` or another dependency path outside the candidate root, do not dereference it directly into a frozen release. Rebuild in an isolated workspace with the lockfile-installed dependency tree, compare the isolated source inputs to the pinned candidate, then bind the materialized artifact manifest and checksums to the effect packet.

### 3. Stage atomically and preserve rollback

Use a unique release directory outside the production release tree, owned by root, with web/runtime readability verified for the intended service user. Copy the exact candidate byte-for-byte, compare file manifests, and record release metadata with counts and SHA-256 values.

Switch a `current` symlink atomically. If a previous preview exists, create a mode-preserving rollback copy or retain its immutable release target. Never delete the previous tree during a preview deployment.

### Existing preview runtime switch

For a preview already routed through an installed vhost and a dedicated service:

1. Record the exact owner effect authority, candidate pin, current target, rollback release, service unit, loopback port, and denied effect domains before mutation.
2. Require the current target to match the expected prior release. Create the successor symlink beside `current` on the same filesystem, then atomically replace `current` with `mv -T`; read back the resolved target immediately.
3. If the proxy vhost and upstream port are unchanged, run `nginx -t` but do not reload nginx. Do not turn a runtime release switch into a proxy or DNS change.
4. Restart only the named preview service after the symlink read-back. Verify active/running, exit status, stable restart count, a new main PID, the process working directory resolving to the candidate release, and the loopback listener before edge probes.
5. Keep the prior immutable release as rollback. A rollback is the reverse symlink plus the separately authorized service activation; do not delete the failed or prior release during preview review.

### Existing Express/static overlay previews

When the accepted candidate is a Vite/SPA static build but the named beta hostname already runs a Node/Express preview service:

1. Inspect the service entrypoint and static-root middleware first. Confirm whether the service serves `public/`, a configured static directory, or a separate API/runtime tree; never assume a dist-only candidate can replace the whole release.
2. Stage a byte-preserving copy of the current immutable release into a new release directory, then overlay only the accepted candidate's generated static files (for example `index.html`, `favicon.svg`, and the hashed `/assets/*` bundle) into the existing static root. Keep the server, API, health route, runtime configuration, and unrelated public files intact for rollback and compatibility.
3. Compare the staged release against the prior release: candidate overlay files must match the pinned artifact hashes, and every non-overlay file must remain byte-identical. Record overlay and unchanged-file counts in the effect packet.
4. Preserve the existing service unit and upstream port when they are still the intended beta runtime. After an atomic `current` switch, run `nginx -t`; if the vhost/upstream is unchanged, do not reload nginx. Restart only the named beta service and verify its working directory resolves to the new release, its loopback listener is stable, and its restart count remains zero.
5. Probe the origin and public edge for the candidate marker, exact hashed assets, health JSON, security headers, and dotfile/backup denial. An unknown route returning the SPA shell with HTTP 200 is an application fallback residual, not a containment pass; record it explicitly instead of silently changing the proxy during a switch-only effect.
6. Inspect service-worker scope before activation. If the old worker only caches legacy paths and the candidate uses a new asset namespace without registering a worker, record that cache interaction as a residual; do not mutate the deployed worker in place.

### Auth-gated SPA previews

When the preview serves a session-gated SPA, the sign-in path is part of the acceptance
surface. A preview vhost that only proxies `/api/` and falls back to `try_files … /index.html`
will answer `/login` with the SPA shell, so the sign-in control loops back into the same
gate — the bundle is fine and the vhost is missing the auth-path rewrite that production has.

- Diff the preview vhost's `location` blocks against the production vhost for the same app
  before blaming the candidate.
- Probe auth routes with GET (`-D -`), require `302` to a real login origin, and follow the
  redirect to confirm the login form actually renders. `curl -I` can disagree; never close on
  a HEAD-only probe.
- Treat the vhost fix as a separate proxy gate: back up the file, `nginx -t`, reload, then
  re-prove the SPA root, hashed assets and `x-robots-tag: noindex`.
- Keep auth `href`s origin-relative in the app; an absolute login origin hides the parity gap.

See `references/auth-gated-spa-preview-parity.md`.

### Mobile first-frame arrival diagnostics

Responsive arrival screens that combine poster/video media with a procedural canvas require early-frame evidence, not only settled screenshots. Capture the exact candidate distribution and the active prior preview separately at `390x844`, `430x932`, and a desktop control viewport, sampling approximately `40ms`, `250ms`, and `1000ms`. Record computed layer visibility/opacity, video readiness/playback state, canvas dimensions, glyph transform/opacity, route state, page errors, and candidate-bound screenshots. A reusable reproduction and evidence-identity recipe is in `references/mobile-first-frame-arrival-diagnostic.md`.

If mobile shows a finished/front poster while delayed media playback prepares, prefer a deterministic mobile canvas-first initial state: gate media by explicit viewport/reduced-motion policy and suppress the affected video/poster layer, while preserving desktop cinematic media and all input/route/accessibility behavior. Add an explicit helper regression for the mobile widths and desktop boundary; run it RED before the repair and GREEN after, then rerun source and distribution browser gates. Evidence-only harness corrections must be separated from product changes, and any acceptance-relevant evidence revision requires a superseding packet and fresh independent review.

### Post-activation result reconciliation

A mutating activation command that exits nonzero after switching `current` is not evidence that the effect was not performed. Treat the result as `EFFECT_UNKNOWN` until independently reconciled. Do not rerun the switch or roll back from the wrapper exit alone.

1. Read `current` and the preserved rollback link and require exact expected targets.
2. Read the named systemd unit independently: `ActiveState`, `SubState`, `ExecMainStatus`, `NRestarts`, `MainPID`, and the configured working directory.
3. Resolve `/proc/<MainPID>/cwd` to the immutable release and verify the expected loopback listener.
4. Probe the origin and public edge for the accepted candidate marker and representative hashed assets.
5. If every postcondition passes, record the wrapper's original exit and the independent reconciliation as separate fields; do not conceal the initial failure.
6. If any postcondition fails, stop and use the separately authorized rollback effect. Do not perform a second restart merely because an early read-back raced startup; use a bounded read-only retry and fresh unit/listener inspection.

The activation verifier itself is part of the evidence surface. Keep the HTTP-to-HTTPS redirect probe on an explicit `http://` base URL and all content probes on an explicit `https://` base URL. A harness that accidentally probes the same scheme can manufacture a false failure or false pass; correct the harness and rerun the full verification matrix before closeout.

See `references/post-activation-readback-reconciliation.md` for the reusable reconciliation and verifier-harness recipe.

For a standalone Next runtime, prefer a dedicated systemd unit with:

- a non-root service user;
- loopback-only `HOSTNAME`/bind address;
- a unique preview port;
- restart and start-time limits;
- `NoNewPrivileges`, private temp/devices, protected system/home/kernel settings, restricted address families, empty capabilities, and a V8-compatible JIT exception if required;
- a working directory and executable pinned to the preview `current` symlink.

The preview service must remain separate from the production dashboard service. A public server binding directly to the network is not a substitute for a loopback service behind the intended proxy.

### 4. Proxy configuration gate

Back up the exact active vhost before editing. Use the narrowest exact hostname and root/proxy location. Preserve or add:

- HTTP-to-HTTPS redirect;
- TLS using an already valid certificate/wildcard only;
- `X-Robots-Tag: noindex, nofollow` for every HTML/health/asset location;
- HSTS, frame, nosniff, referrer, and permissions headers;
- dotfile/backup denial and no directory listing;
- explicit cache behavior suitable for preview;
- no production API, metrics, or billing exposure.

Run `nginx -t` before reload. Existing unrelated deprecation/protocol warnings may be recorded, but syntax failure blocks reload. Reload only the proxy; do not restart production application services as part of a preview cutover.

Header inheritance is a common trap: a child `location` containing any `add_header` suppresses inherited server-level headers. Repeat the full preview header set in affected locations such as `/`, `/healthz`, and asset paths. Verify headers at the public edge, not only in the config. Normalize header names case-insensitively in automated probes; HTTP clients and Cloudflare commonly lowercase them.

Cloudflare edge probes can return transient HTTP 1010 for a default automation user-agent or source fingerprint while a browser-like request reaches the intended vhost. Treat 1010 as an unavailable edge probe, not as preview success or origin failure: retry once with a browser-like user-agent, inspect `cf-ray`/`cf-cache-status`, and separately verify the origin with an exact Host/SNI request. Require the public browser-like route result before reporting preview success.

### Origin-versus-edge probe discipline

- A direct loopback HTTP request can be rejected by an application that enforces HTTPS. Do not disable TLS verification or reinterpret that `403` as a release failure; send the proxy-equivalent `X-Forwarded-Proto: https` header only for a controlled origin check, or use certificate-verified HTTPS with `--resolve` to the local origin.
- After an authorized service activation, an immediate connection refusal may be a startup race. Perform a short bounded read-only retry and inspect the current unit/listener; never repeat the restart merely because the first probe raced startup.
- A public file-like path returning the application’s HTML fallback is not proof that source was exposed, but it also is not a hard-deny result. Check the response content for source exposure, record the fallback status as a containment residual, and mark the preview `PARTIAL` when the accepted contract requires a 403/404. Do not silently repair an out-of-scope proxy route during a switch-only effect.

### 5. Runtime and edge verification

Verify in this order:

1. Preview service active with a new PID and loopback listener.
2. Origin host-header requests return the candidate marker and representative routes.
3. Public HTTPS requests to `/`, `/healthz`, `/login`, `/pricing`, `/docs`, and one disabled/unavailable route return the expected statuses and markers. For a session-gated app, `/login` must reach a real login surface (302 to the login origin or a rendered form), never the app shell with `200`.
4. Public responses contain noindex and the intended security headers; dotfiles/backups are denied.
5. Candidate API behavior is classified separately: same-origin public API calls, live backend/CORS, mock disablement, and auth routes must not be inferred from static HTML.
6. Browser verification at desktop and mobile confirms hydration, navigation, responsive behavior, and representative interaction. If browser execution is unavailable, report HTTP/runtime evidence but leave browser interaction unverified.
7. Re-fetch production root and inspect production service PID/start time to prove preview isolation.

A public `200` with an old marker, a `403` from a catchall, or a health endpoint returning `200` while application routes fail is not preview success.

### Durable deployment-record closeout

Runtime activation and browser verification can complete after the initial deployment record is written. Do not leave a durable record in a transient state such as `ACTIVATED_PENDING_BROWSER_CLOSEOUT` after the closeout gates pass. The final read-only reconciliation must update the deployment record to a terminal state such as `DEPLOYED_VERIFIED`, attach the exact browser-evidence path and viewport matrix, and preserve the original activation facts, rollback target, and residuals. The record status is evidence state, not effect authority: updating it does not authorize a new deployment, reload, rollback, or production promotion.

### Browser integration and headless visual gate

A public `200`, an existing source file, or a static import assertion does not prove that the browser can load the candidate module. Resolve relative imports against the published URL space (for example, a module under `/js/pages/` must be checked for the URL the browser actually requests), then verify the exact runtime request and mount behavior.

1. Prefer a fresh isolated browser context against the exact public HTTPS preview URL. Capture at least desktop `1440x900`, mobile `390x844`, and a reduced-motion context. Wait for `networkidle` plus a bounded settle period; do not use credentials or mutate application state.
2. Record candidate-specific responses for the page module, ambient/visual assets, CSS, and fallback asset. Treat a `404` module request, `Failed to load dynamically imported module`, page exception, or missing mount marker as a candidate defect even when the asset exists on disk and direct curl probes pass.
3. Inspect DOM/runtime markers in addition to screenshots: expected mount/container, Canvas dimensions or fallback state, visible launcher content, rail geometry, page overflow, active focus, and reduced-motion behavior. A fallback may retain inert DOM nodes; verify the effective rendering/fallback response rather than requiring a node to be absent.
4. Visually inspect the captured screenshots for hierarchy, text-safe compositing, focus/locked/unavailable legibility, mobile clipping, and unintended artifacts. Screenshot existence and viewport dimensions alone are not visual acceptance.
5. If desktop browser tooling is unavailable, use an installed headless Playwright/Chromium path when available. If no browser path can run, record browser evidence as unavailable; do not infer visual pass from HTTP, source, or worker claims.
6. Separate inherited console warnings (legacy missing styles, analytics CSP blocks, unrelated auth/404 responses) from candidate-introduced module/load/runtime failures. Keep out-of-scope infrastructure residuals visible; do not repair them during a switch-only preview.
7. If live browser review finds a candidate defect, preserve the deployed release as rollback, issue a successor pin, rerun parent gates and one fresh independent verifier, then re-expose only the repaired successor. Never patch the deployed release in place.

See `the `headless-public-preview-visual-review.md` reference (unavailable in this tree; do not attempt to load it)` for the bounded Playwright evidence recipe and failure classification.

### Owner visual correction and successor closure

A direct owner visual finding is first-class acceptance evidence. It can invalidate an earlier automated browser pass, worker report, or independent acceptance when it identifies a concrete composition defect. Do not defend the prior result or patch the deployed release in place. Preserve the active release, record the finding before editing, create a successor pin from the accepted base, rerun the affected gates, obtain one fresh independent read-only verifier, and only then re-expose the repaired successor under separate owner effect authority.

For owner-facing UI corrections:

1. Reproduce the exact live route/state and viewport before source edits. If the page has an arrival/launcher overlay, enter the target state (for example `#world`) before measuring its layout; inert or hidden arrival DOM can produce false geometry results.
2. Log findings before editing: viewport, route/state, screenshot path, affected selectors/labels, computed rectangles, overlap/clipping/overflow facts, and the desired hierarchy. Treat the screenshot as a defect signal to reconcile with live DOM/CSS, not as permission to guess.
3. For console-like top bars, measure the destination rail separately from the app-bar tiers. Require destination items to stay in one `nowrap` row at every target width. Internal horizontal rail scrolling at narrow widths may be intentional; page overflow or wrapped destination items is not. A compact two-tier mobile app bar is acceptable only when the destination rail itself remains one row and brand/presence/rail boundaries are deliberate and non-overlapping.
4. For rotator controls, compare each control to the card union, plaque, primary CTA, and touch deck. Desktop/tablet controls should frame the card ring or sit clearly outside it; narrow controls may flank the plaque when they remain reachable and do not overlap any protected element. “No overlap” alone is insufficient when the visual hierarchy still makes the controls appear embedded in the ring.
5. Capture fresh candidate screenshots and inspect hierarchy, spacing, legibility, and intended console composition at desktop, tablet, and mobile sizes. Screenshot existence, DOM presence, and passing geometry assertions do not replace visual review.
6. Keep the prior accepted/deployed release available for rollback while the successor is reviewed. A material visual correction creates a new candidate identity even when only CSS/tests change; never carry forward the predecessor pin or verifier.

See `references/owner-visual-correction-successor-workflow.md` for the reusable finding log, entered-state geometry recipe, and successor evidence checklist.

### Service-worker and browser-cache closure

Structural UI overlays need a separate cache-closure classification. Inspect the active and candidate service workers before activation:

- Determine whether HTML, CSS, JavaScript, or vendor assets are cached and whether the candidate changes those paths.
- If the worker caches changed assets, require a candidate-side version/namespace change and fresh browser verification before calling the preview fully closed. Do not mutate the deployed candidate's worker in place; create a successor candidate for a material worker change.
- If the worker passes HTML through but uses stale-while-revalidate for CSS/JavaScript, origin and public `curl` probes prove only the network path. Returning browsers may still render one cached asset generation, so report browser cache freshness as unverified unless a browser upgrade probe passes.
- An explicit owner beta-preview waiver may permit leaving the release live when core origin/edge, containment, and runtime gates pass, but the result is `PARTIAL`/`PASS_WITH_REPORTED_RESIDUALS`, never visual acceptance or candidate acceptance.
- Keep cache residuals separate from route/API evidence. Do not infer browser hydration, interaction, or cache upgrade from public HTML markers alone.

Use `references/ui-overlay-cache-closure.md` for the reusable probe and reporting matrix.

## Successor re-publication

- A successor candidate (even a docs-only one) is a new release identity. Re-stage, re-publish, and read back the new release path and public HTTP status; never leave the preview pointer on the previous candidate's release while the records name the new one.
- Before re-publishing, recompute source equivalence against the independently reviewed source commit (`git diff --stat <reviewed> HEAD -- src/`). If any commit after the reviewed pin touched the shipped source, the earlier review does not cover the current tree and a fresh independent review is required before publishing.
- Keep the preview pointer and the production pointer read back separately on every publication. A preview re-publication must leave the production pointer and production HTTP status untouched, and the report must state both.

## Failure handling and rollback

- If the public hostname is not mapped to the intended vhost, stop before staging or reload; do not use a different hostname silently.
- If the staged Next runtime is served by a static `root`, route requests will fail because `server.js` is not static content. Use a dedicated loopback service plus proxy, or use a genuinely static export; do not mix the two models.
- If preview service activation is blocked or requires additional owner consent, leave the staged release and backup intact, report the exact blocked effect, and do not claim a usable preview.
- If public verification fails, stop the preview service and restore the prior vhost/current target only with the owner-authorized rollback effect. Keep the failed candidate and evidence for diagnosis.
- Never remove the production release, production symlink, or existing rollback copy as part of preview cleanup.

## Evidence report

Report tersely:

```text
DISPOSITION: PASS | PARTIAL | BLOCKED
ACCEPTED PIN: <id + digest>
STAGED RELEASE: <absolute path + hash/manifest>
RUNTIME: <unit, user, pid, port, status>
PROXY: <vhost backup, nginx -t, reload>
PUBLIC EDGE: <hostname + route/status/marker/header evidence>
BROWSER: <pass or unavailable>
PRODUCTION ISOLATION: <root/service evidence>
ROLLBACK: <path and owner-directed action>
UNAVAILABLE/BLOCKERS: <exact items>
```

Acceptance does not authorize preview deployment, and preview deployment does not authorize production publication or cutover.

## References

- `references/static-single-file-preview.md` — pure-static single-file HTML preview pattern (release layout, vhost essentials, cutover order, verification).
- `references/standalone-next-preview.md` — Next standalone runtime versus static-root failure mode, systemd unit shape, and verification matrix.
- `references/standalone-next-symlink-materialization.md` — isolated lockfile build and materialized artifact procedure when standalone dependencies are symlinked.
- `references/post-activation-readback-reconciliation.md` — independent reconciliation when an activation wrapper reports failure after mutation, plus explicit HTTP/HTTPS verifier-base separation.
- `references/preview-edge-header-matrix.md` — public-edge route/header and containment checks.
- `references/next-standalone-preview-closeout.md` — explicit `public/` and `.next/static/` materialization, manifest closure, systemd identity read-back, Cloudflare edge probes, and browser-unavailable disposition.
- `references/existing-beta-overlay-cutover.md` — release-relative beta overlay, runtime-state preservation, atomic activation, and edge residual classification.
- `references/typescript-runtime-launcher-parity.md` — supervisor-equivalent TypeScript smoke, launcher repair before activation, and importing an accepted commit from a bundle into a canonical repository.
