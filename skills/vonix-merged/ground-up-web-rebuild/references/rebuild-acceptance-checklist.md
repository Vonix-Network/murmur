# Ground-up Rebuild Acceptance Checklist

Use this checklist to distinguish a real rebuild from an incremental polish pass.

## Depth

- [ ] User intent classified as polish, recomposition, or ground-up rebuild.
- [ ] Candidate has a new information architecture and section order.
- [ ] Hero narrative, navigation/header, footer, proof sequence, and CTA hierarchy are visibly rethought.
- [ ] Candidate includes a meaningful product interaction or explorable workflow.
- [ ] Mobile is a designed composition, not desktop cards stacked vertically.
- [ ] No unexplained blank/reserved-height regions in normal content flow.

## Truth and scope

- [ ] Included/excluded routes are pinned.
- [ ] Live pricing, roster, config, signup/beta, billing, trust, and security facts are preserved or explicitly approved for change.
- [ ] Dynamic data remains live-backed; unavailable/loading/error states are explicit and compact.
- [ ] Only candidate-owned paths changed; no live release/control-plane paths touched.

## Viewports and interactions

- [ ] Browser checks at 360/390, 768, and 1440; add 1920 and 320/375 where sensitive.
- [ ] `document.documentElement.scrollWidth === window.innerWidth` at target widths.
- [ ] Normal content has no accidental overflow; decorative overflow is masked by an intentional container.
- [ ] Home/logo link, menu trigger, banner actions, footer links, CTAs, and new interactive controls have accessible names, visible focus, and >=44px effective targets.
- [ ] Anchor navigation clears sticky chrome and optional banners.
- [ ] Reduced-motion mode remains readable and usable.

## Acceptance and preview publication

- [ ] Parent-owned diff read-back, typecheck, lint, build, and focused browser checks pass.
- [ ] Independent verifier receives exact candidate hashes and fresh gates.
- [ ] Any P2 accessibility or viewport finding is repaired and re-verified against new hashes.
- [ ] Acceptance is separate from deployment authority.
- [ ] Preview publication uses an immutable release, atomic switch, public-route verification, and recorded rollback target.
