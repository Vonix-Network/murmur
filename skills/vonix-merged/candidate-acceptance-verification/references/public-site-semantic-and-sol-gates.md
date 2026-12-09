# Public-site semantic and Sol acceptance gates

Use for a ground-up public marketing-site candidate after parent-owned deterministic gates and before any preview/publication effect.

## Candidate identity

- Pin workspace, base `HEAD`, tracked diff, complete untracked path set, and acceptance-relevant file hashes.
- Re-enumerate the live candidate immediately before verification. Any source, docs, generated artifact, or path change creates a successor candidate and invalidates prior review.
- Treat existing `.next`/static output as stale unless its build identity and source relationship are independently proven.

## Required independent Sol output

Create/truncate a unique durable output-last-message file before launching the real Routera/Codex Sol route. The complete output must contain:

```text
VERDICT: ACCEPT | REJECT | BLOCKED
CANDIDATE: exact workspace + base/candidate identity
CHECK_PLAN: expected checks
EVIDENCE: commands/probes with real results
FINDINGS: P0/P1/P2/P3, or none
SCOPE: bounded-path disposition
EFFECTS: none observed for read-only verification
REASON: concise decision
```

`exit=0`, process completion, output-byte count, clean logs, confidence, or a prose-only review is not a verdict. Empty, stale, partial, duplicated, truncated, or candidate-mismatched output fails closed. Read the output file and run log back after completion; inspect process state before retrying after timeout/orphan recovery. Never reuse a prior verdict after a candidate change or rejection.

## Public route semantic closure

For every scoped public route:

- exactly one primary `<main>` landmark;
- exactly one route `<h1>`;
- shared header and footer are present once;
- all substantive route sections and interactive controls are inside the intended `<main>`;
- route-level banners, promotional/affiliate components, docs sidebars, and wrappers are intentionally placed and included in the semantic audit;
- docs navigation may be a separate `nav`, but it must not leave required controls accidentally outside the route's main landmark;
- inspect current source and current rendered/built DOM, not only stale compiled output.

A route can have one `h1` and still fail if it has zero or multiple mains, or if CTAs/navigation controls are outside the intended main region.

## Responsive and overlay checks

Capture or inspect at desktop, tablet, 390px, and 360px for relevant public routes. Check:

- no accidental document horizontal overflow;
- no clipped primary text, status pills, buttons, or instrument panels;
- panel `borderRadius` and `overflow: hidden` do not create oversized clipping due to theme scaling;
- fixed overlays do not cover primary content or leave unreachable controls;
- mobile menu is absent from DOM when closed, a sibling outside the header subtree when open, fixed to the viewport, and keyboard-accessible;
- `aria-modal` dialog focus trap handles Tab/Shift+Tab from the dialog root and at both ends, Escape closes, focus returns to the opener, and desktop resize closes it;
- background inerting covers all page regions that can receive focus, while explicitly excluding the dialog itself.

One screenshot, a route HTTP 200, or a CSS presence check is insufficient evidence for responsive acceptance.

## Truthfulness and live-data gates

- Signup/beta UI is enabled only by authoritative `signup_enabled === true`; missing, malformed, failed, or unavailable config must fail closed.
- Pricing, model, agent, and status surfaces use the public live API contract and distinguish loading, unavailable, empty, simulated/example, and live states.
- Never add fabricated production fallback values to make a local preview look complete.
- Claims about learning, memory, live control, server actions, availability, or customer capability require source-backed proof. Otherwise label them designed, simulated, pending proof, locked, or unavailable.
- Mock data is opt-in local development only and must not enter production rendering by default.

## Parent gate interpretation

`git diff --check`, TypeScript, lint, and a successful build prove code hygiene/compilation only. They do not prove semantic landmark closure, responsive rendering, honest live-data behavior, or independent acceptance. If a build is blocked by a read-only filesystem, record the exact blocked gate and use only an independently rerun equivalent (for example `tsc --noEmit --incremental false`) for that sub-check; do not claim the blocked command passed.
