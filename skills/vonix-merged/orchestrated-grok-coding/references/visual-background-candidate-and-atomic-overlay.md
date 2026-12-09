# Visual background candidates and atomic public overlays

Use this reference when an owner supplies a still/final frame for a product background and asks a CLI worker to animate it, especially when the result is destined for a beta/static release.

## Candidate contract

- Preserve the supplied canonical frame unchanged and record its SHA-256. Keep alternate reference images clearly separate from the shipped source.
- Let the worker add local motion layers (canvas/CSS/Web Animations or equivalent) without introducing uncontrolled WebGL or external media/network behavior.
- Preserve existing arrival timing, Skip, reduced motion, fallback, accessibility, and sound contracts unless the owner explicitly changes them.
- Initial arrival must not call `HTMLMediaElement.play()` or enable audible playback. A trusted sound-control gesture may unmute and call `play()` exactly once for activation; mute reversal must pause without an extra play call.
- Test normal, reduced-motion, mobile, manual Skip, media rejection/fallback, exact timing, no overflow, no page errors, no unexpected external requests, and security-negative paths.

## Worker and verifier boundaries

- A normal Grok exit, worker summary, or generated screenshot is only candidate evidence.
- Read the actual worker transcript/result, changed paths, and artifact hashes before pinning.
- If an independent verifier rejects a candidate, preserve that candidate as rejected audit evidence. Create a successor workspace/pin for a repair; do not patch the rejected pin or reuse its verdict.
- A verifier process that has no complete durable verdict is no verdict. Do not accept from exit status, an open process, or partial transcript.

## Static beta overlay pattern

For a service that serves `current/public` from an accepted release:

1. Confirm the live pointer, service state, working directory, proxy topology, disk headroom, and rollback release.
2. Copy the verified active release to a new release directory; do not rebuild or alter backend/data/dependency files during the overlay.
3. Overlay only the allowlisted built `public/*` artifacts. Compare inherited files byte-for-byte outside that allowlist and verify the service user can read every staged artifact.
4. Back up the pre-effect public tree and relevant proxy configuration. Hash the backups and record the new stage/backup manifests.
5. Run immediate pre-effect checks against the exact accepted pin and owner effect authority, then atomically switch the `current` symlink and restart only the named service.
6. Read back service readiness, `/healthz`, exact edge-served asset status/content/hash, browser behavior, Nginx syntax, and rollback retention. If the first probe races service restart, classify it as an operational residual and rerun after readiness.
7. Record the deployment effect with exact timestamps, active/previous releases, changed paths, hashes, service state, residuals, and `EFFECTS=EXACTLY_RECORDED`.

Do not purge a CDN or edit backend/auth/database/DNS/credentials merely to make a visual candidate appear current. If cached non-fingerprinted content may remain, record the residual and rely on fingerprinted asset verification or a separately authorized purge.
