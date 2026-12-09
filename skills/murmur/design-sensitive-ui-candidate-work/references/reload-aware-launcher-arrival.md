# Reload-aware launcher arrival verification

Use this reference when a launcher/loading/arrival surface is missing only after a user has entered the application or selected a route.

## Why the fresh-load test lies

A fresh hashless navigation and a browser reload are different startup inputs:

- `page.goto(origin + '/')` commonly reports navigation type `navigate` and may enter the launcher arrival path.
- After entry, the address bar may contain `#world` or `#district/<id>`; `page.reload()` reports `reload` and exercises persisted-route startup.
- An explicit district deep link opened in a new tab should usually remain direct navigation. Do not fix the reload symptom by rewriting every hash navigation.
- A path such as `/anything` is still hashless; an unknown hash such as `/#section` is not the same route and may fall back according to the router.

## Reproduction matrix

1. Create a context with persisted state, for example `vonix.world.preview.entered=1`.
2. Navigate to the bare launcher URL and capture the immediate state before the arrival timer settles.
3. Enter the world, select a district, and record the exact URL hash.
4. Run a deliberate new-tab navigation to that district URL; assert that the direct deep-link contract remains intact.
5. Run `page.reload()` on the same district URL; assert that the startup route is `#arrival`, the arrival surface is visible, and the world surface is hidden before the timer completes.
6. Activate skip/enter and assert the settled route returns to `#world` or the intended post-arrival state.
7. Repeat at desktop/mobile sizes and with reduced motion. Reduced-motion uses a shorter timer, so sample early and wait beyond the actual timer rather than using one fixed delay for every mode.

## Browser assertions

A useful state snapshot includes:

```js
{
  hash: location.hash,
  navigationType: performance.getEntriesByType('navigation')[0]?.type ?? null,
  scene: window.__APP__?.getState?.().scene ?? null,
  arrivalVisible: isVisible(document.querySelector('[data-ref="arrival"]')),
  worldVisible: isVisible(document.querySelector('[data-ref="world"]')),
  scrollWidth: document.documentElement.scrollWidth,
  innerWidth
}
```

The exact global and selectors vary by app. The invariant is that navigation type is observed before startup state is constructed, and the test records both direct navigation and actual reload outcomes.

## Implementation boundary

A narrow implementation normally:

1. reads the browser navigation entry before creating initial state;
2. treats launcher entry and `navigationType === 'reload'` as arrival startup;
3. preserves normal `hashchange` handling and deliberate direct deep links;
4. keeps persistence, skip, reduced-motion, accessibility, and route semantics unchanged.

Do not infer a reload from `location.hash` alone. Do not use a persisted `entered` flag as proof that the visual arrival surface should be skipped. Do not make the public verifier test only an already-settled world state.

## Evidence contract

Record separately:

- persisted-state setup;
- exact URL before and after entry;
- navigation type observed;
- immediate arrival snapshot;
- settled post-timer snapshot;
- direct deep-link snapshot;
- reload-arrival snapshot;
- skip result;
- desktop/mobile/reduced-motion results;
- page errors and overflow checks;
- exact source/build/artifact identity.

A passing fresh navigation, a screenshot after the timer, or an HTTP 200 alone does not prove reload-aware arrival behavior.
