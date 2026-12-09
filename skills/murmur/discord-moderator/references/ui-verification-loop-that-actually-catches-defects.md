<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## UI verification loop that actually catches defects

A screenshot is not a test. Drive the page over CDP with the cache disabled and
assert on the computed DOM:

- Navigate with a cache-buster (`/control?cb=<n>`) and `Network.setCacheDisabled`,
  or a stale `/admin.js` runs old code against new markup and you debug a ghost.
- Per tab: click it, then assert the active pane is non-empty, contains no
  `Couldn't load` / `Is not defined` / `NaN`, and count its rendered records.
- Assert every loader name the page needs is a function:
  `names.filter(n => typeof window[n] !== 'function')` — a missing loader is a
  silently dead tab.
- Assert no duplicate `id=` attributes across the whole document; a colliding id
  makes `getElementById` return the wrong node and a renderer writes into the wrong
  container.
- Mobile: `document.body.scrollWidth === window.innerWidth` at 400px, plus the
  computed `grid-template-columns` collapsed to one column.
