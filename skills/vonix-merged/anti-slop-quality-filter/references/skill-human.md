# Human & accessibility concern (antislop-human)

The UI must stay usable by people with different eyes, hands, and setups. Accessibility is not extras bolted on at the end; it is part of the core promise that the UI holds up (C-4). Mobile layout mechanics (breakpoints, grids, tap targets) live in `references/skill-layoutmobile.md`; this file keeps only the mobile details that exclude people: zooming and the on-screen keyboard.

## Color & contrast

- **Low-contrast text** — light grey on white, thin body text, muted labels chosen to look "elegant". Excludes low-vision users and everyone in bright light. Fix: WCAG AA minimums (R-25), 4.5:1 normal / 3:1 large (18px+). Compute the ratio; do not eyeball it.
- **Text over a photo or gradient** — white text over an image checked at one bright spot. Contrast is local: where the image is light the text drops below 4.5:1 even if the hero "looks" fine. Fix: add a scrim or solid block behind the text, then verify the worst spot, not the best.
- **The grey-on-grey hallucination** — "dark grey on black" or "light grey on white" claimed to pass AA without computation. The most common accessibility hallucination; the eye overestimates contrast on grey pairs. `#555555` on black is 2.8:1 and fails. Fix: never assert a pairing passes. Run the checker or the formula; when neither is possible use the reference table.
- **Non-text contrast** — interactive components (buttons, icons, input borders, focus indicators, chart segments) distinguished from their background by less than 3:1. Fix: 3:1 for every component boundary and status indicator against adjacent colors (WCAG 1.4.11); pair icons with a text label meeting 4.5:1.

### The contrast checker

Three layers, most to least convenient.

**Script** (this skill's `scripts/contrast_check.py`, invoke through the `terminal` tool):

```
python3 <skill_dir>/scripts/contrast_check.py "#FFFFFF" "#777777"
# ratio: 4.48:1
# normal text (4.5:1): FAIL
# large text  (3.0:1): PASS
```

Takes two hex colors (with or without `#`), prints the ratio and both verdicts, exits 0 only when both pass so it can chain. `--selftest` re-derives the reference table below from this file and recomputes every row. Use `python` on Windows, `python3` on macOS and Linux. The script exists so agents stop hallucinating AA; if it is unavailable, the formula and table below are complete on their own. Never block on it.

**Formula (WCAG 2.x):**

1. Ratio = (L1 + 0.05) / (L2 + 0.05), L1 the lighter relative luminance, L2 the darker.
2. Relative luminance per channel, `c = hex / 255`: if `c <= 0.03928`, `c_lin = c / 12.92`; otherwise `c_lin = ((c + 0.055) / 1.055)^2.4`.
3. `L = 0.2126*R + 0.7152*G + 0.0722*B`.
4. Round to two decimals; 4.5:1 normal text, 3:1 large text (18px+, per R-25). Maximum 21.0 (black on white).

**Reference table** (computed with the formula):

| Pairing (text on background) | Ratio | Normal text (4.5) | Large text (3.0) |
|------------------------------|-------|-------------------|------------------|
| Black on white | 21.00 | Pass | Pass |
| White on black | 21.00 | Pass | Pass |
| White on #333333 | 12.63 | Pass | Pass |
| White on #666666 | 5.74 | Pass | Pass |
| #777777 on white | 4.48 | Fail | Pass |
| White on #888888 | 3.54 | Fail | Pass |
| White on #999999 | 2.85 | Fail | Fail |
| #555555 on black | 2.82 | Fail | Fail |

Sanity check, not a substitute. Any pairing not listed, or anything near a threshold, goes through the formula or the script.

## Keyboard

- **Removed focus outline** — `outline: none` / `outline: 0` with no replacement. Keyboard users cannot see where they are; R-32 forbids it outright. Fix: keep or replace with a visible `:focus-visible` style meeting the same contrast bar (3:1 against neighbors).
- **Mouse-only patterns** — hover-only menus, click-open dropdowns that will not keyboard-open, drag-and-drop with no keyboard fallback. Fix: logical tab order in visual order, activation with Enter or Space, dialogs closable with Escape (R-32, R-26).
- **Broken tab order** — focus jumps, skips content, or lands on hidden elements because DOM order does not match visual order. Fix: source order matching visual order, skip links for long pages, and never `tabindex="-1"` on real content except inside a controlled focus trap such as a dialog.

## Focus & states

- **Weak or invisible focus indicator** — a focus ring the same color as the background, only on hover, or thinner than a 1px border. Fix: visible indicator on every interactive element, 3:1 against adjacent colors, in every theme shipped (R-32, R-34); check dark and light.
- **Color-only feedback** — success/error/status by color alone (red error text, green border, tinted chip). Excludes color-blind and low-vision users and disappears in forced-colors mode. Fix: pair every color signal with text, an icon, or a pattern; error states are text first ("Password must be at least 8 characters"), not just a red border.
- **Missing UI states** — no empty/loading/error state, or states that are invisible: a spinner with no text, an empty screen with no explanation. R-27 requires the three states; the accessibility angle is that each must be perceivable and informative. Fix: an explicit empty message, a loading state with text, an error state saying what happened and how to proceed.

## Zoom & mobile use

- **Text that cannot zoom** — fixed pixel font sizes, or containers with `overflow: hidden` clipping text at 200% zoom. Users must be able to resize text (WCAG 1.4.4). Fix: fluid type that reflows, no clipping containers on text, verify at 200% zoom on a narrow viewport (R-35).
- **Mobile keyboard covers the form** — inputs at the bottom of the viewport hidden behind the on-screen keyboard with no scroll-into-view. Fix: focused input scrolls into view above the keyboard, with enough bottom padding that the field is never covered; test on a real device or an emulated keyboard.

## Human skill checklist (all must be yes)

- Every text/background pairing verified against the checker (formula, table, or script), including text over images and gradients? (R-25)
- Every interactive component boundary and status indicator at 3:1 against its background?
- Focus indicator visible, high-contrast, present on every interactive element in every theme? (R-32, R-34)
- Every interactive element reachable and operable by keyboard, dialogs closable via Escape, no `outline: none` without a replacement? (R-32, R-26)
- Empty, loading, and error states present and perceivable, not color-only? (R-27, C-4)
- Text resizable to 200% without clipping, and the mobile keyboard never covering a focused input? (R-35)
