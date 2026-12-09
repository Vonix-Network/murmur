<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Mobile is a separate layout, not a narrowed one

This owner works from a phone. A desktop-first console with a sticky sidebar and wide
tables does not merely look cramped on a 390px viewport — **sideways-scrolling tables
hide columns entirely**, which reads to him as data that is missing rather than data
that is off-screen.

- Convert tables to **stacked cards** below ~860px, and label each cell from a
  `data-label` attribute so a stacked row still says which column the value came
  from. Without the label the layout is unreadable even though it fits.
- Turn the sidebar into a horizontal scrolling tab strip, pinned to the top.
- Make modals **full-viewport** with a sticky action bar and `env(safe-area-inset-bottom)`.
- Set form inputs to `font-size: 16px` on small screens — anything smaller makes iOS
  zoom the whole page on focus, which feels like the layout breaking.
- Give touch targets ≥38–40px and drop hover-only affordances under
  `@media (hover: none) and (pointer: coarse)`.
- **Verify with a measurement, not a glance:** assert
  `document.documentElement.scrollWidth === clientWidth` at 390px, and assert the
  computed `display` of a table row changed to `grid`. "It fits" is a guess;
  `390 === 390` is evidence.
