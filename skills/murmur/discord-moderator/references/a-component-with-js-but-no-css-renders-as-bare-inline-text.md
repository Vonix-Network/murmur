<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A component with JS but no CSS renders as bare inline text

Eight classes existed in `admin.js` and in **no stylesheet** — `mini-avatar`,
`td-user`, `role-chip`, `role-select`, `td-mono`, `td-actions`, `audit-row`,
`review-empty`. An avatar `<span>` therefore rendered as a letter with no box, flush
against the username, so the members list read `OOGPargon` and `Mmrxd` — which looks
like duplicated data, not a missing style. The entire audit feed had no layout.

- **Audit class coverage; do not eyeball the page.** Extract every class the JS
  creates (`el("div","x")`, `className =`, `classList.add`) and diff it against the
  selectors defined across all CSS files. A non-empty diff is the bug list.
- **Two adjacent strings that should be separated by a box is the fingerprint.** A
  missing style is invisible in code review and obvious in a rendered check.
- **`0.7rem` at a 14px root is 9.8px.** Fractional-rem tokens computed to 9.8–10.5px
  for labels, hints and badges — unreadable at a glance. Pin small text to real pixel
  sizes (11.5–13px) and verify with
  `[...document.querySelectorAll(sel)].map(e=>parseFloat(getComputedStyle(e).fontSize)).filter(n=>n<11)`.

Console editor and chart-building patterns (master-detail layout, read-modify-write
for JSON columns, time-series shaping, range-selector and data-provenance rules):
`references/admin-console-surface.md`.

Theming and third-party component adoption (theme completeness checking, Tailwind
compilation, self-hosted font subsets, CSP capability measurement, mounting a
self-initialising component): `references/console-theming-and-csp-assets.md`, with
`scripts/csp_capability_probe.py` to measure the policy empirically.

**Assert the output changed, not that the control responded.** A range button can gain
`is-active`, fire its handler, and still leave the chart showing the same series — a
chart loader called once at boot never refetches. Same for any toolbar control: click it
and assert the *rendered data or labels* differ. Two rounds of "I fixed the chart" were
spent on a selector that only checked button state while the chart never reloaded.
