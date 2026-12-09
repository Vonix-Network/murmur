<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## A theme is a complete design system, not an override layer

The failure is easy to ship and hard to see. Layering `themes/spark.css` on top of
the existing `admin.css` measured **170 selectors overridden and 208 base selectors
untouched** — so the first theme's typography, spacing and colour decisions leaked
through and the result read as half-applied. It was half-applied.

Detect it before shipping:

```python
def selectors(css):
    css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
    out = set()
    for m in re.finditer(r'([^{}]+)\{', css):
        out.update(s.strip() for s in m.group(1).split(','))
    return out

base, theme = selectors(base_css), selectors(theme_css)
print(len(base & theme), "overridden", len(base - theme), "untouched")
```

A non-trivial `untouched` count means the theme is a skin. Either style those
selectors deliberately or accept them as the base's decisions — but say which.

### Enforce completeness with a generated inventory

Hand-writing "every component" from memory fails: the first pass missed 123
classes, each of which rendered as an unstyled fallback. Generate the list from the
markup and the JS, then diff against the stylesheet:

```python
# collect from class="…", el("div","x"), className =, classList.add/toggle
# then: missing = need - styled(css)
```

Ignore-list these, they carry no visual rule of their own: state hooks
(`is-active`, `is-spinning`, `is-up`), the body marker, `bi-*` icon glyph classes
(generated from the icon font file, never a theme's job), and template fragments
picked up from JS interpolation (`is-`, `is-${…}`). Filter the fragments by
rejecting names containing `$`, `` ` ``, `{`, quote or paren characters, ending in
`-`, or shorter than 3 chars.

Both themes then pass at the same count (`246/246`). A theme that passes but is a
stub is still a stub — also assert the file is more than a token block and
contains the sidebar selector.

### `[hidden]` must be in every theme

Omitting `[hidden] { display: none !important; }` does not merely lose a reset:
a component's own `display: grid` outranks the bare attribute, so **every modal
painted open on load and Close did nothing**. The owner reports "random windows I
can't close". Put the rule in the theme and make the checker fail a theme that
drops it.

### Runtime theme selection

- Apply the stylesheet from a small synchronous script in `<head>` (not a deferred
  one): a deferred sheet paints the default theme first and then swaps, which is a
  visible flash on every navigation.
- Resolution order: `?theme=` → `localStorage` → a `data-theme` attribute the server
  stamped on `<html>`. The server value is the fallback that survives blocked
  storage (private mode throws on `localStorage`).
- Persist a `?theme=` link into storage on arrival, or a shared link looks right once
  and reverts on the next page.
- An unknown theme id must fall back, never 404 or panic — stale bookmarks outlive
  theme removals.
