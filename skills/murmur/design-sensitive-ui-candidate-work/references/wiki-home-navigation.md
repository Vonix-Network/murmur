# Wiki home navigation

Use this recipe when a documentation or wiki home page needs better wayfinding, especially when the owner says it feels like a generic game-guide template.

## Contract

- The home route has one primary wayfinding model: a full-width route map, section index, or equivalent navigation band.
- Do not show both a global sidebar and a contextual/helper sidebar on home. Those rails compete with the route map and make the page read like a generic template.
- Keep contextual sidebars on listing/article routes only when they expose useful local context.
- Build route links, labels, and counts from the canonical category/registry data; do not maintain a second hand-written category list.
- Use truthful empty/unavailable states. Counts are evidence from the current corpus, not atmosphere.
- Preserve keyboard navigation, visible focus, semantic landmarks, accessible names, reduced-motion behavior, and the existing route/effect boundaries.

## Procedure

1. Capture the current home at desktop, tablet, and narrow-mobile widths. Record the first-fold hierarchy, visible rails, route links, and horizontal bounds before editing.
2. Compare the rendered first fold with the named reference at matched widths. If the owner reports visual sameness, identify the shared structural grammar (for example: two rails, a centered article column, or a card wall) before touching colors or type.
3. Inspect the renderer and canonical category registry. Confirm which function emits the shell, which data structure owns category labels/counts, and which routes consume the same navigation helpers.
4. Add one home-only route map before the featured/article content. Use direct links, short descriptions, and registry-derived counts; keep the information scent clear without reproducing the reference's markup, copy, or artwork.
5. Make the home shell single-column/full-width and omit the sidebar markup on that route when possible. Do not merely hide both rails with CSS if the server renderer can make the DOM honest; hidden duplicate navigation still confuses accessibility and browser assertions.
6. Keep listing/article shells unchanged unless the request explicitly includes them. This isolates the information-architecture correction and makes the candidate reviewable.
7. Render and assert, for every contracted viewport:
   - exactly one home route-map landmark;
   - no visible home sidebar/helper rails and no duplicate navigation labels;
   - every route-map link has an accessible name and resolves to the intended category route;
   - counts in the rendered page equal the canonical registry values;
   - `document.documentElement.scrollWidth === document.documentElement.clientWidth`;
   - focus is visible and the route map remains reachable by keyboard.
8. Run deterministic source/render gates, inspect the actual pixels, and retain labeled screenshots. A passing DOM probe does not prove the composition is distinct; a screenshot does not prove the route data is truthful.

## Review checklist

- The first fold answers “where do I go?” before asking the visitor to scan article cards.
- Desktop uses the available width instead of spending it on two sidebars.
- Tablet and mobile collapse the route map into readable rows/columns without overflow or tiny text.
- The route map is visually an index/navigation surface, not five unrelated promotional cards.
- The owner can distinguish home wayfinding from article-context navigation at a glance.
- Reference influence is limited to measured interaction/layout principles; brand, copy, assets, and implementation remain original.
