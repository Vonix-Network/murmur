# Console-launcher UI candidate brief

Use this reference when an owner says a UI still feels like a website, asks for a launcher/console setup, supplies a console-social interaction reference, or rejects a prior visual pass.

## Product translation

Treat the correction as a product interaction requirement, not a request for another color pass:

- The primary selector is an operating surface, not a bounded web carousel.
- The usable stage/viewport carries the composition; avoid hard visible rail edges, narrow centered reading columns, and equal dashboard tiles.
- The focused destination should own the visual stage. Neighboring destinations may remain visible as spatial context, but they should be subordinate and still interactive.
- Focus changes should communicate a deliberate spatial handoff with short, purposeful, one-shot motion. The interaction must remain understandable without motion and must honor both media-query and class-based reduced-motion paths.
- Truthful availability, locked, sign-in, empty, and live states remain explicit. Do not add invented activity, census counts, users, ranks, comments, or online presence to make the surface feel inhabited.
- Preserve route semantics, keyboard/gamepad/pointer input, accessibility labels, responsive behavior, and existing external-egress boundaries.

## Reference handling

Console or social products such as Nintendo Miiverse may be used as behavioral inspiration: low-friction access to community context, expressive human-scale feedback, and a sense that destinations are places rather than marketing cards. Do not copy artwork, branding, trademarks, or proprietary assets. Translate principles into the target product's existing visual language and data truth.

## Brief construction

For design-sensitive work, state intent, outcomes, current visual evidence, and anti-goals before implementation details. Include:

1. The owner's exact correction and the observed failure mode.
2. The desired interaction model and what must feel different.
3. The behavioral reference and the permitted/non-permitted translation.
4. Exact owned files and forbidden systems/effects.
5. Semantic, accessibility, reduced-motion, truthful-state, and responsive requirements.
6. Deterministic gates that can be run without a browser.
7. A separate visual/browser/owner gate; static tests do not establish visual quality.

Do not prescribe a CSS architecture, component tree, animation name, or layout algorithm unless the owner explicitly asks for that implementation. Let the selected design-capable route choose the mechanism while keeping the outcome contract fixed.

## Route selection

When the owner names Opus 5 or Grok 4.6 for UI design, invoke that exact model through its real approved CLI route. A generic visual-design skill may provide supporting vocabulary, but it is not the design authority unless the named route researched or built the candidate. Never select a model by role-playing it inside the prompt.

## Interruption recovery

If a coding worker is interrupted after making edits but before returning its result:

1. Inspect the live worktree and changed-path allowlist; do not replay the interrupted tool calls blindly.
2. Locate the exact persisted worker session if available and inspect its last durable action.
3. Resume that exact session only after re-pinning the current candidate and requiring a fresh delta read. If the session is unavailable, use a new successor run; do not claim same-lineage continuation.
4. Treat the missing or partial worker report as a blocker to worker self-report, not as proof that the candidate is bad or good.
5. Re-run parent-owned tests, syntax, diff, forbidden-effect, identity, and manifest gates from the current candidate. Record the interruption explicitly.
6. Keep acceptance, deployment, publication, and owner effects separate from the recovered candidate.
