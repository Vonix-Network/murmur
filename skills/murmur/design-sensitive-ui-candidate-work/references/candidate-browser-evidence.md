# Candidate-bound browser evidence

Use this reference when a UI candidate has successor pins, responsive repairs, or visual acceptance gates.

## Evidence identity

- Use one unique report filename and screenshot directory per candidate pin.
- Put `candidate_id`, exact commit, and exact tree in every structured browser/visual report.
- Hash the report and every screenshot into the final candidate manifest.
- If a harness writes to a stale hard-coded path, copy it outside the source tree, retarget the output, and rerun against the exact checkout. Do not use a copied report as fresh evidence unless it was generated from that exact candidate.
- To review a dirty predecessor without changing its worktree, save its base commit and a `git diff --binary`, hash the patch, and reconstruct it with `git archive <base> | tar -x -C <scratch>` and `git apply <patch>` from the scratch checkout. Inventory untracked files separately: review artifacts are not build inputs, but actual untracked source must be included and hashed. Build or confirm Cargo freshness on the exact source, then hash the executables. Store the predecessor evidence separately from the successor; it cannot accept the successor.
- If the reconstructed checkout lacks JS test dependencies, read the first full failing test before treating the aggregate as a regression. With byte-identical `package.json` and lockfile, link a known installed `node_modules` into the scratch test directory and rerun the complete suite. Do not install or modify dependencies in the original candidate just to review it.

## Fresh screenshot packet and visual submission

1. Identify each source independently: static site commit plus dirty-file hashes, application commit/tree, and the exact executable hash. Snapshot only the allowlisted public UI assets; do not copy runtime profiles, credentials or user content into the review packet.
2. Start the candidate application with an isolated synthetic home, loopback bind, gateway/scheduler disabled when irrelevant, and no real provider credentials. Serve the frozen site separately. Record the absence of authenticated/live-data workflows instead of filling screens with invented activity.
3. Start a headless browser with its own disposable user-data directory. Let it allocate its debugging port (`--remote-debugging-port=0`) and read `DevToolsActivePort` from that directory; do not attach to an assumed port or an owner's browser.
4. Capture desktop and mobile routes plus important interaction states: primary operator view, settings/menu open, first-run setup, and representative product-page sections. Enter the real settings route or click its visible control after initialization; require the active tab and a loaded field or an explicit terminal error before capture. An HTTP 200, a mounted hidden panel, or `Loading…` does not prove the settings view is usable. Wait for fonts; record actual viewport, device scale, title, route, scroll offset, expansion state, page exceptions and failed requests. Check essential control bounds against their own clipping parents as well as page scroll width: a clipped toolbar can hide an action even when the root reports zero overflow.
5. Keep viewport captures at their natural aspect ratio. Retain full-page images separately, and make a labeled contact sheet for reviewer orientation; shrinking a very tall page into one tile makes typography and control defects unreadable.
6. Supply the contact sheet as actual image input and the original paths as supporting evidence. With a single-image CLI, the validated submission shape is `hermes -p <profile> chat --provider <owner-approved-provider> --model <live-verified-model-id> --oneshot -Q --ignore-rules --format stream-json --image <contact-sheet.png> --query-file <product-and-review-brief.md>`. Keep the brief source-allowlisted and read-only; use only necessary toolsets and capture output under a unique review root. This is an input/submission recipe, not proof a substantive visual review finished.
7. Require the returned review to distinguish observed pixels from source-inferred problems and untested behaviors. A model init event proves selected model metadata, not successful image understanding, provider-backend attestation, review completion or acceptance.
8. Terminate only the application/browser processes this capture owns, close its static server, verify its listener is gone, remove its synthetic home/browser profile, and retain screenshots, source hashes and sanitized browser results. Confirm the original source/showcase remains unchanged.

Do not translate a clean screenshot run into working-product evidence: zero browser exceptions, failed loads and overflow do not exercise settings saves, chat/tool execution, approvals, cancellation, microphone input, setup submission or native desktop behavior. Reduced-motion captures also leave motion quality unverified.

## Route inventory triage

1. Prove a known-good route before counting the sweep. Read the active pane in the real browser and choose a marker that it actually exposes. For icon-only controls, assert the visible element and its accessible name rather than looking for that name in `innerText`.
2. Store one verdict per mapped entry: passed, failed assertion, or inconclusive harness error. A navigation timeout that prevented an assertion is not a product defect. Record the URL, expected and observed destination, marker, and exact packaged executable hash.
3. To prove a shell alias repair, run the same driver against both packaged binaries, with separate fresh loopback homes. Include the default route, supported fragments, slash variants from the contract, and an unknown fragment that must refuse navigation. Assert the actual selected tab or visible panel, not its label in a tab strip. If the contract calls for the very same shell without a redirect, compare the HTML body SHA-256, content type, and Content Security Policy, and verify that the browser stays on the alias URL without loading the legacy controller. Hash the driver too so a reviewer can reproduce the comparison.
4. In a separate required-auth fixture, configure the server's real auth mechanism using disposable synthetic configuration, but make the denial requests without credentials. Compare status, content type, and `Location` on both builds. Assert the documented denial or redirect on known control routes independently of equality; two `500` responses reproduce a setup error, not access control. Never copy credentials or profiles from a live installation for this test.
5. If a matcher or fixture is wrong, preserve the original ledger, fix the harness, and rerun **both** binaries with the corrected harness and identical cases. Cite only the corrected ledger for comparative totals; old captures can remain diagnostic without becoming evidence for the corrected count.

## Responsive overlap matrix

At each required viewport, measure and record intersections for:

- all visible cards vs rotor controls;
- selected card/action row vs rotor controls;
- rotor controls vs plaque/console;
- system launcher vs HUD legend/note/console;
- touch deck vs HUD legend/console when touch controls are visible.

Include desktop, tablet, narrow mobile, and portrait cases required by the product. Use touch emulation where the touch deck is part of the user path. A matrix with `ok=true` and `failures=[]` is useful only when its report and screenshots are bound to the exact candidate.

## Repair escalation

One responsive defect can justify a bounded repair. Two defects in the same layout family justify a complete overlap audit, updated regression assertions, fresh screenshots, a successor pin, and a fresh independent verifier. Do not silently patch the accepted predecessor in place.