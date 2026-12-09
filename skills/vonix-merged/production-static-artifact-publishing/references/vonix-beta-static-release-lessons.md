# Direct-root Astro beta release lessons

Use this reference for accepted Astro/Vite static candidates served from a fixed nginx root, especially when the authoring tree is dirty or not a Git repository.

## Candidate and review-packet integrity

1. Freeze the exact candidate pin and recompute every declared source, `dist`, and generated-file hash immediately before review.
2. Build the verifier brief from the frozen pin/manifest, not from a predecessor brief or manually copied hash. In particular, verify `dist/index.html` and the full dist-tree digest independently.
3. If a verifier reports a mismatch between the brief's expected hash and the current pin while the pin and artifact agree, treat it as a packet-integrity defect: reconcile the brief against the pin, preserve the no-verdict run, and rerun the independent review against the unchanged candidate. Do not mutate a valid candidate merely to satisfy a stale expected value.
4. Any actual candidate/source/generated-file change after review creates a successor pin and requires fresh parent gates and independent verification.

## HTML fallback and service-worker closure

For live-data UI changes, make the initial HTML truthful without JavaScript: expose an explicit unavailable/empty state, keep loading text hidden by default, and let startup JavaScript switch the component to loading before ready/unavailable transitions. Add a deterministic source-and-generated-output regression gate for this contract.

If the HTML behavior, hero, route, layout, or above-the-fold CTA changes, bump `SW_VERSION` in the same candidate, rebuild, and verify that `public/sw.js` and `dist/sw.js` are byte-identical with marker-derived cache names. A direct marker GET does not replace the browser upgrade probe; if browser execution is unavailable, record that gate as unavailable rather than claiming cache closure.

## Non-Git static release identity

When the candidate tree is not a Git repository, do not fabricate a commit or claim commit completion. Use the canonical pin digest, source-scope hashes, exact dist manifest/tree digest, Hermes acceptance record, and retained release directory as the durable identity and rollback authority.

## Atomic beta closeout

1. Inspect the current beta symlink, vhost hash, public page/headers, and rollback release.
2. Stage the exact accepted `dist` byte-for-byte in a unique release directory; compare file paths, byte counts, per-file SHA-256 values, and the canonical tree digest.
3. Recheck the current symlink and vhost preconditions immediately before the effect.
4. Replace the beta `current` symlink atomically. If the vhost is unchanged, do not reload nginx solely for the directory exchange; still run `nginx -t` and verify nginx is active.
5. Verify the public edge matrix: representative routes/assets, candidate markers, service-worker marker and `no-cache`, noindex/security headers, dotfile/backup denial, unknown-route `404`, retained rollback, and a separate production-isolation probe.
6. Report preview publication separately from Hermes acceptance and owner effect authority. Preserve inherited warnings (for example, a stale health marker or unrelated nginx deprecation warning) as explicit residuals instead of changing unrelated configuration during the preview.
