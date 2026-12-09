# First-frame media and static-overlay closure

Use this reference when a public arrival/video surface briefly shows an old render, stale poster, or wrong image before the intended video plays.

## 1. Reproduce the rendered path

A previous DOM/source pass is not enough. Use a fresh browser context against the public URL and sample early points such as 40 ms, 250 ms, and 1,000 ms. Record:

- `video.poster` attribute and resolved URL;
- `video.readyState`, `paused`, `currentTime`, `muted`, `display`, and `opacity`;
- arrival/world visibility, computed z-index, and the top element at the viewport center;
- request URLs and page-owned console exceptions;
- screenshots only as observations, paired with DOM/media read-back.

The useful decision is whether the browser requested/bound an obsolete poster while the video was still loading, or whether the wrong layer is actually above the video. Keep inherited CDN analytics/challenge warnings separate from application exceptions.

## 2. Prove the poster provenance

Inspect the exact poster asset and the exact MP4/WebM. If the poster came from an old Blender/render frame, extract frame 0 from the shipped video rather than inventing a replacement still:

```bash
ffmpeg -y -v error -i public/arrival/chamber.mp4 \
  -frames:v 1 -vf format=rgb24 \
  public/arrival/chamber-first-frame-<candidate>.png
```

Hash and dimension-check the derivative. Give it a unique candidate-specific URL so a CDN cannot reuse the old poster bytes. Prefer `preload="auto"` when shortening the cold-load interval is part of the fix, but preserve autoplay, muted/defaultMuted, playsinline, loop, fallback, sound gesture, Skip, reduced-motion, and the supplied video assets.

## 3. Add the regression before the repair

Add a focused expectation that the app uses the unique video-derived poster and the intended preload value. Run it against the unmodified baseline and require RED. Then implement the change and require GREEN before broad gates. Update every source/browser assertion that intentionally names the old poster; do not leave contradictory stale tests.

Minimum deterministic closure:

- focused regression GREEN;
- full unit suite;
- smoke and production build;
- browser matrix including desktop, mobile, reduced-motion, fallback, sound gesture, Skip, and zero-network behavior;
- cold-load diagnostic against the built artifact.

## 4. Reconcile the live deployment topology

Do not assume the built candidate's `dist/` is the live root. Inspect the unit, process working directory, server static mapping, current pointer, public root, and active overlay manifest. Compare the actual live public tree with the accepted predecessor and derive the byte-different overlay mechanically.

For a mixed Node/Express release, restart may execute unrelated startup writes. Inspect the startup path before choosing a restart. If the accepted change is static-only and restart would cross the requested boundary, keep the service running and atomically replace only the accepted public files under the stable serving path. Apply assets before the HTML shell, use temporary sibling files plus `os.replace`/same-filesystem rename, read back every target hash, test readability as the actual worker, and preserve the current release pointer.

## 5. Establish rollback before effect

Before any overlay:

- archive the exact current release or static root;
- record per-path pre-effect hashes, including `absent` for newly introduced files;
- create a complete composed stage from the current release and overlay only the accepted generated paths;
- run nginx syntax/readability checks;
- revalidate the live hashes immediately before mutation.

Retain both the previous release and the backup archive. A changed HTML shell plus new fingerprinted assets is not a reason to delete the old poster or old release.

## 6. Verify the real edge

Use browser-faithful requests (a normal User-Agent and the same compression behavior as the accepted probe). Store `wire_bytes` separately from `body_bytes`; hash the body after decompression. Verify:

- root and health route status;
- exact new JS/map/poster hashes and content types;
- HTML references the new fingerprinted bundle;
- JS references the new poster and intended preload;
- the old poster is not requested or referenced by the active bundle;
- the browser sees the new poster, reaches `readyState=4`, advances with `paused=false`, and remains muted on arrival;
- service remains active/running and no unintended restart/database effect occurred;
- every non-overlay live file matches the composed stage;
- the rollback archive is readable and hash-verified.

An edge-transformed HTML body may differ from the origin bytes; use exact hashes for immutable assets and markers/header/status checks for transformed HTML. A client 403 from an incomplete verifier request is a harness issue until a browser/curl-faithful request reproduces it.

## 7. Record the distinction clearly

The deployment record must distinguish:

- accepted candidate identity and independent review;
- static overlay paths and exact hashes;
- active release pointer versus active static overlay;
- service restart and database effects (`NOT_PERFORMED` when withheld intentionally);
- rollback path/archive;
- inherited CDN residuals versus candidate-origin defects.

A successful source build, a single HTTP 200, or a worker self-report is not first-frame acceptance. The rendered path and the exact edge bytes must agree.
