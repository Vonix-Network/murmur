# Venary SPA scroll containment — the `min-height: 0` rule

Every Venary-served SPA (admin.vonix.network, disadmin.vonix.network,
social.vonix.network, messenger.vonix.network) uses the same shell pattern:

- `<html>, <body> { height: 100% }`, `body { overflow: hidden }`
- A root container pinned to `100vh / 100dvh`
- A grid or flex shell inside it (columns: sidebar | main | details)
- One scrollable region per column (conversation list, message list, table body)
  marked `flex: 1 1 auto; overflow-y: auto`

When the "viewport isn't locked" or "I can't scroll the messages / list / table",
the cause is **almost always** the flex/grid `min-height: auto` default.

## The bug

Flex and grid items default to `min-height: auto` (and `min-width: auto`). That
means a flex/grid child **refuses to shrink below its content size**. So an
inner scroll container (`overflow-y: auto`) never gets a chance to clip — it
just expands its parent until the whole shell pushes past the viewport. The
root has `overflow: hidden` so the page itself can't scroll either. Total
lockup.

Symptoms:
- Page is taller than the viewport with no scrollbar.
- The scrollable inner div has content but its `scrollTop` is always 0 and
  `scrollHeight === clientHeight`.
- DevTools: the grid track or flex column is taller than its parent.

## The fix (recipe)

Walk from root to scroll target. Every flex/grid container in the chain needs
`min-height: 0` (and `min-width: 0` for horizontal):

```css
/* 1. Root: cap it and clip overflow defensively. */
#app-root {
  height: 100vh;
  height: 100dvh;
  overflow: hidden;
}

/* 2. Grid shell: must allow shrinking inside the 100dvh parent. */
.app-shell {
  display: grid;
  grid-template-columns: ...;
  height: 100%;
  min-height: 0;
  min-width: 0;
}

/* 3. Each grid track that contains a flex column with a scroll child. */
.app-shell > .sidebar,
.app-shell > .main,
.app-shell > .details { min-height: 0; min-width: 0; }

/* 4. The scroll target itself stays as-is — flex:1 + overflow-y:auto. */
.main__list {
  flex: 1 1 auto;
  overflow-y: auto;
}
```

The scroll child does NOT need `min-height: 0` — it's the **ancestors** that
were blocking it. Adding `min-height: 0` to the scroll target itself does
nothing useful and can mask the real problem.

## Where this bites in the Venary tree

- `messenger.vonix.network` — fixed 2026-06-26. `#messenger-root`,
  `.msg-shell`, and each of `.msg-sidebar / .msg-thread / .msg-details`
  needed `min-height: 0`. The inner `.msg-thread__list` is the scroll target.
- `admin.vonix.network` / `disadmin.vonix.network` — same pattern. If a new
  admin page lays out a left-rail + scrolling table and "the table won't
  scroll", check this first.
- `social.vonix.network` — same pattern.
- Mobile `100dvh` behaviour: keep `100dvh` (not `100vh`) so iOS URL-bar
  resize doesn't break layout; the rule is orthogonal to the
  `min-height: 0` fix.

## How to verify

Frontend-only change — nginx serves `/var/www/VenaryService/public/` live.
**No `systemctl restart venary` needed for CSS-only edits.** Hard-refresh
(Ctrl+Shift+R) to bypass the cached stylesheet.

Quick browser check after the patch:

```js
// In DevTools console on the affected page:
const root = document.querySelector('#messenger-root');           // or #app
const shell = document.querySelector('.msg-shell');                // or .app-shell
const scroller = document.querySelector('.msg-thread__list');      // the overflow:auto target
console.log({
  rootH: root.getBoundingClientRect().height,
  shellH: shell.getBoundingClientRect().height,
  scrollerH: scroller.getBoundingClientRect().height,
  scrollHeight: scroller.scrollHeight,
  canScroll: scroller.scrollHeight > scroller.clientHeight,
});
```

Pre-fix: `scrollerH` >> viewport, `canScroll` is `false` even though
`scrollHeight` is huge (the scroller is taller than itself because the
ancestors let it expand).
Post-fix: `rootH === shellH ===` viewport, `scrollerH` fits the column,
`canScroll` is `true` once messages exceed the column.

## Pitfall: per-row `min-height` is unrelated

Don't confuse `min-height: 0` (which removes the auto-shrink floor on a
flex/grid item) with setting `min-height: 24px` on a row to avoid empty
collapse. They look similar in CSS but solve opposite problems. The fix here
is always `min-height: 0` on the **container**, never on the scroll target.
