# Owner-authorized beta preview waiver

Use this reference when the owner explicitly wants a beta/preview URL updated promptly for manual review and has waived exhaustive preview testing.

## Contract

A beta preview is an external effect, but it is not candidate acceptance and it never authorizes production publication. Bind the effect to the exact candidate pin, artifact root, hostname, and preview-only scope. Keep production, DNS, credentials, billing, and unrelated services outside the effect.

## Fast path

1. Confirm the exact candidate pin, parent build/type/static gates, artifact manifest, service-worker/cache closure for structural HTML changes, and no secret-like content.
2. Inspect the current beta target and preserve its immutable release as rollback.
3. Stage the exact artifact byte-for-byte in a unique release directory and switch the beta `current` target atomically.
4. Verify nginx/config syntax before reload or confirm the unchanged static vhost needs no reload.
5. Check origin and public-edge representative routes, expected candidate markers, noindex/security headers, dotfile denial, unknown-route behavior, and production isolation.
6. Do not hold deployment only because browser rendering or formal independent acceptance is unavailable when the owner explicitly waived those preview blockers. Report those gates as unavailable/not performed rather than silently treating them as passed.
7. Send a concise Discord update headed `# Beta preview published`, including the review URL, candidate/release identity, key HTTP/containment evidence, rollback path, and `production unchanged`.

## UI review boundary

A UI-polish review is optional and useful when available, but it is not a deployment blocker under this waiver unless it finds a concrete safety, artifact-integrity, route, or public-edge defect. Never claim visual acceptance from source/build/HTTP checks alone.

## Required closeout language

Use `preview published for review`, not `accepted` or `production released`. State the exact browser/formal-acceptance limitation and retain the prior beta release until the owner requests cleanup or rollback.
