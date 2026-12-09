# Cache-safe static visual promotion

Use when an owner corrects a shipped visual asset or asks for a supplied image to become the live application background.

## Candidate rules

- Identify every supplied image by exact path and SHA-256. Record which image is canonical and which images are reference-only; do not infer identity from descriptions or attachment order alone.
- Keep the real intro video/media layer separate from the main-app background layer. Do not replace a required video intro with a still image or audio-only element.
- Implement local ground smoke/particle continuation as a separate bounded layer when requested. Preserve reduced-motion and zero-network behavior.
- If a corrected image reuses an old public URL, assume a CDN may continue serving old bytes. Prefer a unique content-specific or versioned URL, then update source, tests, manifests, and public verification together.

## Promotion gates

1. Prove the candidate asset is byte-identical to the owner-supplied canonical image.
2. Run parent tests, build, browser matrix, and diff/path checks with fail-fast handling; never let `tee` mask a failed command.
3. Obtain one independent Terra read-only verdict against the exact pin. SOL is not a review route.
4. Stage with an inherited-file comparison, backup, and atomic release/symlink activation. Keep the previous release for rollback.
5. Verify both origin/stage and the public edge. Fetch the exact public asset URL and compare its SHA-256 to the canonical image; a passing origin check is not public proof.
6. Recheck the actual video state at the edge: visible/playing muted on arrival, trusted-gesture sound enable, mute without rewind, and fallback on rejected play. Do not accept a still-image or audio-only substitute.
7. Record CDN/cache residuals explicitly. Do not claim a clean pass when an inherited URL still serves stale bytes; either use a unique URL and reverify or roll back.

## Failure and rollback

If public verification finds an old cached asset at a reused URL, atomically roll back to the retained release before changing the candidate. Preserve the failed public evidence, create a successor with a unique URL, rerun gates and Terra review, then stage and verify again. Never purge CDN/control-plane state implicitly.