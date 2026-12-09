# Sticky header scroll treatment — keep nav semantics stable

Session lesson from Vonix home-site header work: a sticky navigation bar can feel broken when scroll state changes both **container chrome** and **nav item styling**. If the user says they like how the options look now and want that kept on scroll, treat the nav item visual language as invariant.

## Pattern

- Top of page: transparent header over hero; nav labels/icons are plain/bold text, no nav-container background, no filled active chip.
- Scrolled: only the **header/background wash** appears so content remains readable while sticky; the nav item treatment stays the same.
- Active route: use a small underline/accent/glow, not a gradient-filled chip, when the overall desired style is "plain floating options".
- Hover/focus: keep transparent or subtle color lift; avoid reintroducing chip fills in `.is-scrolled` selectors unless the user explicitly asks for a different scroll state.

## Pitfall: scroll trigger tied to another component

Do not key header `.is-scrolled` to ticker/hero geometry unless the desired behavior is explicitly "change after that element leaves the viewport." Ticker height, hydration, layout shifts, or component removal can make the sticky state feel unreliable.

Default reliable trigger for "header wash appears once page leaves top":

```js
const h = document.querySelector('.site-header');
if (h) {
  const compute = () => h.classList.toggle('is-scrolled', window.scrollY > 1);
  window.addEventListener('scroll', compute, { passive: true });
  window.addEventListener('resize', compute, { passive: true });
  compute();
}
```

## CSS shape

```css
.site-header { position: sticky; top: 0; background: transparent; }
.site-header.is-scrolled .header-bg { opacity: 1; }

.nav, .site-header.is-scrolled .nav {
  background: transparent;
  border-color: transparent;
  box-shadow: none;
  backdrop-filter: none;
}

.nav-item,
.site-header.is-scrolled .nav-item {
  color: #fff;
  font-weight: 800;
  text-shadow: 0 2px 12px rgba(0,0,0,.7);
  background: transparent;
}

.nav-item.is-active {
  background: transparent;
  box-shadow: none;
}
.nav-item.is-active::after {
  content: '';
  position: absolute;
  left: .8rem;
  right: .8rem;
  bottom: .28rem;
  height: 2px;
  border-radius: 999px;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  box-shadow: 0 0 12px color-mix(in srgb, var(--accent), transparent 35%);
}
```

## Verification

- Build or typecheck the site.
- In browser/Playwright, check at `scrollY=0` and after `window.scrollTo(0, 200)`:
  - header remains sticky/fixed at the top
  - `.is-scrolled` toggles from false to true
  - nav items do not gain filled backgrounds
  - active item is still recognizable via underline/accent
