# Dashboard visual QA: internal scrollport and persistent panels

Use this reference when a dashboard panel appears absent, clipped, or replaced during browser QA—especially when the host SPA uses a fixed viewport shell with an inner scrolling `<main>`.

## Principle

A screenshot at scroll position zero is not proof that a panel is missing. A `document.documentElement.scrollHeight` equal to the viewport is also not proof that the page cannot scroll: the Hermes shell commonly gives an inner `<main>` `overflow-y: auto` while outer containers remain fixed-height or `overflow: hidden`.

## Gate sequence

1. Load the exact live preview URL with a real browser at 1440, 768, and 390 CSS pixels.
2. After the live data/render-ready marker, inspect the target panel and walk ancestors until finding the nearest element whose computed `overflow-y` is `auto` or `scroll`.
3. Record the scrollport’s `clientHeight`, `scrollHeight`, `scrollTop`, and the panel’s `getBoundingClientRect()` before scrolling. Also record document/root `scrollWidth` versus `clientWidth`; do not treat intentional horizontal scrolling inside a tab strip as page overflow.
4. Scroll the real scrollport using geometry relative to the scrollport, not the panel’s `offsetTop` alone:

```js
const panel = document.querySelector('.target-panel');
let scrollport = panel;
while (scrollport && scrollport.parentElement) {
  if (/auto|scroll/.test(getComputedStyle(scrollport).overflowY)) break;
  scrollport = scrollport.parentElement;
}
const before = panel.getBoundingClientRect();
const sr = scrollport.getBoundingClientRect();
scrollport.scrollTop += before.top - sr.top - 16;
const after = panel.getBoundingClientRect();
const visible = after.bottom > 0 && after.top < innerHeight;
```

5. Assert the panel is visible after scrolling and capture a follow-up screenshot. For a responsive stack, verify the primary stage precedes the panel in the grid/DOM and that the panel’s own body remains readable/scrollable.
6. Check `pageerror` and console output separately. A WebGL performance warning is not a page failure unless it causes a render failure, page error, missing canvas, or broken interaction.
7. Reconcile screenshot, DOM geometry, computed visibility, and live API data before changing CSS or rolling back. Treat a below-fold panel as a layout/scroll question, not as missing data.

## Persistent overview acceptance

For a 3D-primary dashboard with a persistent 2D tactical overview, the desktop gate requires both the 3D canvas and overview panel to be simultaneously visible. Tablet/mobile may intentionally stack them; the overview must be reachable through the host scrollport, retain the same real topology, and have no page-level horizontal overflow. Record whether compact tab/summary rows use deliberate scoped horizontal scrolling.

## Preview boundary

A parent-gate-passed dashboard preview may be staged under explicit owner preview authority while independent verification is unavailable, but it must remain `UNACCEPTED`. Record exact candidate and live asset hashes, service/PID, rollback target, browser evidence, verifier route/error, and effects performed. Never relabel screenshots, tests, service health, or worker output as Hermes acceptance.
