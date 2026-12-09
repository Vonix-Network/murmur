# Mobile & responsive layout concern (antislop-layoutmobile)

Principle: **mobile layout is a different layout, not the desktop layout at a smaller size.** It must reflow: re-stack, rescale, and re-order with intent. Every pattern below is a way a layout fails to reflow. Governing rule for the whole file is R-03 (mobile layout is part of the design, not an add-on).

## Breakpoints

- **Desktop-only layout** — one layout state for every screen; mobile is the desktop squeezed into a phone. Fix: define a real mobile state at the width where the content stops working; columns stack, sizes drop, order changes where the content needs it. If the mobile view is the desktop view at a smaller width, the layout is not done.
- **Breakpoint driven by device list** — breakpoints named after phone widths (375px, 414px, 768px) chosen because "that is the iPhone size". Device widths change every year. Fix: place breakpoints where the content actually breaks, found by narrowing the viewport and watching where it snaps.
- **Mobile styled last** — a long desktop stylesheet with a small media query at the end fixing one or two reported things. An override patch is not a mobile design; the base styles stay tuned for a wide screen. Fix: mobile as a designed state with its own deliberate sizes and stacking, verified as a whole (R-35).
- **Two-state layout** — exactly two states (single column below one breakpoint, wide multi-column grid above) with nothing defined in between; tablet and small-laptop widths inherit whichever is closest. A page is a continuous range of widths. Fix: define real states where content stops working, typically three (single column, then two columns, then the full grid), and verify by dragging the viewport through the whole range (R-35).

## Scale & sizing

- **Desktop-sized everything** — padding, gaps, hero heights, card sizes carried unchanged to mobile. Fix: a mobile size step (smaller type scale, tighter section padding, smaller gaps) while keeping tap targets at their minimum.
- **Fixed pixel type** — font sizes that never change between desktop and mobile. Fix: fluid type (`clamp()`) or a smaller type step at the breakpoint; verify at a narrow width (R-06, R-35).
- **100vh sections** — hero and section heights set to `100vh`, filling the phone screen and overflowing the visible area because `100vh` includes browser chrome. Fix: size sections to content (`auto`), or use `dvh` where a real full-height section is intended.
- **Huge empty padding** — desktop-scale section padding (96px, 128px) kept on mobile, creating deserts of space. Fix: reduce section padding at the breakpoint to roughly half or less; check the page scrolls at a natural density.

## Grids & stacking

- **Columns that don't collapse** — a multi-column grid keeping side-by-side columns on mobile; columns shrink, text wraps awkwardly, elements collide. Fix: collapse to a single reflowing column at the breakpoint, each item full width, re-verified at a narrow width (R-35).
- **Fixed-width grid** — `grid-template-columns` in fixed px, or grid areas that cannot reflow, forcing overflow or collision. Fix: `minmax()` with `auto-fit`/`auto-fill` so tracks shrink and wrap, and grid areas that collapse at the breakpoint. Fluid by default, rigid only where a fixed size is deliberate.
- **Forced 12-column** — a 12-column system forced onto mobile content needing one or two columns. Fix: columns follow the content; the 12-column span only where that many things genuinely sit side by side.

## Overflow

- **Horizontal scroll leak** — the page scrolls sideways because an element is wider than the viewport (a table, code block, image, long unbroken string). The most common overflow slop, because the offender is off-screen in the desktop preview. Fix: find the wider element and contain or reflow it (table reflow or scroll container, wrapping code block, `max-width: 100%` images); verify zero horizontal scroll at the narrowest target (R-35).
- **Overflow hidden clipping** — `overflow: hidden` on a container clipping content at narrow widths, hiding text or controls. Fix: let the container grow, wrap, or collapse at the breakpoint; clip only where cropping is the design intent (a thumbnail), never where it hides content.
- **Fixed-width children** — flex or grid children with a fixed px width or `min-width` bursting out of their parent. Fix: relative units, `flex-wrap`, fluid widths, `min-width: 0` on grid children.

## Tap targets

- **Under-sized targets** — controls smaller than about 44 x 44 px, easy with a cursor, hard with a thumb. Fix: minimum touch area 44 x 44 px via padding or a larger hit box even when the visual is smaller; verify at a phone width (R-35).
- **Targets too close** — large targets packed with no gap, so a thumb hits the wrong one. Fix: a clear gap between adjacent interactive targets so the press areas do not overlap.
- **Hover-only interactions** — menus, reveals, and tooltips that exist only on hover; there is no hover on a touchscreen. Fix: a tap equivalent for every hover interaction, plus visible `:active` feedback so a tap registers; test with touch alone (R-35).

## Mobile navigation

- **Nav that stays desktop** — the desktop top bar kept as a row of links on mobile, crowding, wrapping, or spilling. Fix: collapse into a mobile pattern at the breakpoint (bottom nav for the handful of primary destinations, or a menu for the rest); primary destinations stay one thumb tap away (R-35).
- **The bare hamburger** — everything hidden behind an unlabeled hamburger, so a user never realizes the menu exists. Fix: label it ("Menu") or keep primary destinations visible and hide only secondary ones; if a menu is the only route to something important, that reachability has to be obvious.
- **Bottom nav that eats content** — a fixed bottom bar over the content, covering the last list items, final button, or the form being completed. Fix: reserve the bar's height (scroll padding, safe-area insets); verify the last item is reachable at a narrow width (R-35).
- **Sticky nav steals the screen** — a sticky header or tall bottom bar holding a large fixed height, letterboxing the content. Fix: keep fixed nav compact, collapse or shrink on scroll; navigation should be present, not the main occupant.

## Layoutmobile skill checklist (all must be yes)

- Layout reflows into a distinct mobile state rather than a squeezed desktop? (R-03)
- Defined states across the width range, so tablet and small-laptop widths are never a stretched stack or a crammed grid? (R-03, R-35)
- Sizes (type, padding, gaps, section heights) use a mobile scale, not desktop sizes unchanged? (R-03, R-05)
- Multi-column grids collapse and stack instead of colliding? (R-03)
- No horizontal overflow and nothing clipped? (R-03)
- Interactive targets at least 44 x 44 px with spacing between them? (R-03)
- Hover-only interactions have a tap equivalent with visible feedback? (R-03)
- Navigation reflows into a mobile pattern instead of a squeezed desktop row? (R-03)
- Fixed nav bars never cover content and respect safe areas? (R-03)
- Layout verified at mobile breakpoints? (R-35)
