# Mobile first-frame arrival diagnostic

Use this reference when a responsive arrival/loading screen combines a poster, video, procedural canvas, and timed transition.

## Reproduction contract

Settled screenshots are insufficient for a first-paint defect. Capture the exact candidate distribution and the active prior preview separately at:

- `390x844`
- `430x932`
- desktop control, typically `1440x900`

For each viewport, sample approximately `40ms`, `250ms`, and `1000ms` after a cold reload. Record:

- visible arrival/world state and route hash;
- computed opacity/z-index/visibility for poster, video, canvas, and overlays;
- video `paused`, `readyState`, `currentTime`, and playback-start timing;
- canvas dimensions and glyph transform/opacity;
- page errors and candidate-introduced console errors;
- a screenshot for each sample.

Use the exact built distribution for the candidate. If a public baseline is needed, write it to a separately named baseline artifact; never mix it into candidate-bound evidence.

## Diagnosis pattern

A common mobile failure is:

1. the video or poster is the top layer;
2. the poster represents a finished/front composition;
3. asynchronous `play()` starts later or begins at frame 0;
4. the user sees front state → snap-back → late animation.

Confirm this by comparing the first sample with the video/canvas state, rather than inferring from a settled frame. A procedural canvas and glyph may already have the correct initial transform while the poster layer causes the visible flash.

## Preferred repair pattern

For a mobile-only timing defect, make the intended procedural/canvas state deterministic before first paint:

- gate cinematic media playback by reduced-motion and viewport policy;
- suppress or hide the delayed poster/video layer on the affected mobile breakpoint;
- keep the canvas running from its intended initial transform/opacity;
- preserve desktop cinematic media, route semantics, controls, keyboard/touch/gamepad paths, and reduced-motion behavior;
- avoid patching a deployed release in place; issue a successor candidate.

A helper such as `shouldPlayArrivalMedia({ reduceMotion, viewportWidth })` should have explicit tests for the affected widths and the desktop boundary. Run the focused test RED before implementation and GREEN after, then run source and distribution browser gates.

## Evidence identity hygiene

- Bind every diagnostic JSON, screenshot, browser report, and verifier packet to the exact candidate ID and pin where applicable.
- Use distinct filenames for successor candidates; do not rerun an R11 diagnostic into an R10-named output or overwrite a prior baseline.
- A harness assertion failure is not a product failure: inspect the raw captured values, correct only the harness, and rerun.
- When acceptance-relevant evidence changes, supersede the prior packet/verdict and obtain a fresh independent review; do not silently mutate an existing acceptance record.

## Preview closeout

For an existing Express/static preview, stage a byte-preserving copy of the current immutable release and overlay only the accepted distribution manifest. Read back unchanged inherited-file count and zero inherited drift, atomically switch the preview pointer, preserve the prior release as rollback, and restart only the named preview service. If the vhost/upstream is unchanged, run `nginx -t` without reloading nginx. Public verification must include exact candidate assets, markers, containment, browser runtime, and both mobile widths.
