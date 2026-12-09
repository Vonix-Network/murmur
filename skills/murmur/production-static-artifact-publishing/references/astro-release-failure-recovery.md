# Astro Release Failure Recovery and Reproducibility

Use this reference when a direct-root Astro/Vite release has a staged-build mismatch, a public visual-gate failure, or a service-worker verification race.

## 1. Reconcile before building

- Keep the frozen candidate immutable.
- Compare candidate source against the current live source and derive an exact changed-path allowlist.
- Compose a temporary build tree from the current live source plus only those pinned paths.
- Exclude generated directories, dependency trees, rollback directories, previews, logs, and protected secret-bearing files from source identity checks.
- Require the composed source tree to match the frozen candidate source identity before building.

## 2. Interpret staged-build differences narrowly

A fresh build may differ from the frozen dist because a generator emits a build-time value. For example, a generated JSON route may contain only a new `generated_at` value while its `mediaById`/payload is identical.

1. List every differing dist path.
2. Parse the differing file rather than comparing only a file hash.
3. Remove only the explicitly identified volatile field in memory.
4. Compare the remaining semantic object and byte/content counts.
5. Publish the already-frozen dist, not the freshly regenerated variant.
6. Record the volatile field, the normalized equality result, and the exact frozen hashes.

Any difference outside the explicitly proven volatile field is a hard block. Never broadly ignore generated files or accept a whole-tree mismatch as “probably timestamps.”

## 3. Prove a visual defect before rolling back

A screenshot finding is a hypothesis until checked against the live page:

- Inspect the actual image element: `complete`, `naturalWidth`, `naturalHeight`, and bounding rectangle.
- Read computed `object-fit`, `object-position`, and `aspect-ratio`.
- Compare the source image ratio with the rendered frame ratio. A wider source in a narrower `object-fit: cover` frame crops both sides.
- Inspect the source asset itself for edge-critical text, HUD, or gameplay content.
- Re-render at the failing viewport and at mobile before deciding.

If the DOM/CSS/asset evidence proves a real defect, do not repair in place on the live release.

## 4. Roll back safely

Before effect, retain:

- a mode-preserving archive of the current live dist;
- backups of every source path that the candidate will overwrite, plus an existence record for candidate-added paths;
- the unchanged vhost hash and a tested rollback directory.

For a same-filesystem static root, use an atomic exchange such as:

```sh
mv -T --exchange --no-copy /var/www/site/dist /var/www/site/.dist-publish-candidate
```

On a failed public visual gate:

1. Verify the live dist is still the failed candidate and the retained sibling is the prior release.
2. Restore only the backed-up source paths; remove candidate-added paths that did not exist before.
3. Reconstruct or otherwise verify the pre-release source identity.
4. Exchange the live dist back to the retained prior release.
5. Run `nginx -t`; do not reload an unchanged vhost unnecessarily.
6. Verify local index/worker hashes and public title/H1/worker marker.
7. Preserve the failed candidate, backup, and rollback record.
8. Build a successor candidate with a new pin and fresh gates. Do not reuse the failed candidate’s acceptance record.

## 5. Service-worker probe timing

Seed the exact immediately preceding runtime/static cache names in a fresh browser context, navigate to the candidate, and wait for the worker to activate/control the page. The worker may not create the new namespaces until page requests run through its fetch handler. Reload once, then assert the post-reload cache list contains the new namespaces and no old namespace. Assert activation, control, worker marker, title, and H1 separately.

An assertion against the first `caches.keys()` result immediately after `navigator.serviceWorker.ready` can be a race and is not a valid failure by itself.

## Evidence to retain

Record the candidate pin, pre/post index and worker hashes, source changed-path list, backup path, atomic-exchange result, `nginx -t` result, public HTTP/read-back result, visual finding and DOM/CSS proof, normalized build comparison (if used), and whether the candidate was published, rolled back, or remains isolated.
