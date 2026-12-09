# Single-file UI export: building it, and adopting someone else's

Use when a web UI must be handed over as one self-contained `.html` — for an
external agent to polish, for offline viewing, or as a review artifact — or when
an owner sends back such a file and asks for it to be run.

## Two modes, and why the distinction is load-bearing

A static file that looks live is a lie by layout. The export must always be able
to say which mode it is in, and the ONLY trustworthy signal is the protocol it was
loaded over:

```js
var isFileProtocol = String(location.protocol || '').indexOf('file:') === 0;
```

- `file://` → serve from the embedded snapshot; show the banner.
- `http(s)://` → use the real `fetch`; **remove the banner**, because "panels show
  captured data" is false while a live backend is answering.

A shim installed unconditionally makes the same file unusable when served: every
`fetch` resolves from the snapshot even with a working server behind it, and the
operator sees `offline snapshot has no data for <endpoint>` for endpoints the
backend answers 200 on. Gate the shim on the protocol.

## The snapshot shim

Wrap `fetch` and resolve from an inline `<script type="application/json">` payload,
rejecting anything un-snapshotted **loudly** rather than hanging:

```js
return Promise.reject(new Error('offline snapshot has no data for ' + path));
```

Strip the query string before lookup (`String(path).split('?')[0]`) so a request
with parameters still hits its captured entry.

Record `__meta` beside the captures — source URL, UTC timestamp, and a note
stating that panels show captured data and live streaming/voice are unavailable.
That note is what makes the banner honest instead of decorative.

## Build the script list from the page, not from memory

An export builder keeps its own list of assets to inline, and the page grows
faster than the list. A stale list silently ships a UI where whole modules do not
exist — the session manager, the HUD, the pane system, the voice pickers — and
those panels render *empty*, which reads exactly like a broken feature rather than
a missing script.

Before building, diff the builder's list against the actual document:

```bash
grep -nE '<script src=|<link[^>]*stylesheet' index.html
```

Every entry must appear in the inliner in the same order (globals defined by one
module are consumed by a later one, so order matters as much as membership).
Snapshot every endpoint the shell reads, not only the `/api/*` prefix — a chat
transport may live on a different prefix and will be absent from the capture while
looking like it should have been included.

## Verify the artifact, not the build log

- Count external references; it must be **zero**:
  `grep -cE '<script src=|<link[^>]*href="http|@import' file.html`
- Open it from `file://` in a browser and assert the modules exist
  (`typeof window.X`), the pane count, and that **no console errors** fired.
- Assert the banner text is present, so the snapshot labels itself.
- Sample the screenshot for distinct colours. A blank or unrendered page and a
  correct one both produce a file; a couple of thousand distinct colours proves
  something actually painted.

## Adopting a third-party export

When the owner hands back a polished single-file build to run:

1. **Inventory before wiring.** External refs, size, title, which modules it
defines, whether its data is embedded or fetched, and whether it is a redesign or a
re-skin. Do not assume it is an evolution of your own export.
2. **Find its data layer.** An embedded snapshot plus a `fetch` override is the
common shape; that override is what must become protocol-conditional.
3. **Re-apply every fix the source tree has.** An adopted bundle is a fork of an
older state and will reintroduce defects already fixed upstream — check the
speech-owner rule, the autoplay handling, and anything else the assets carry.
4. **Keep what is genuinely better.** A rebuilt pane set, command palette, or
visual treatment can be a real improvement over the source shell; adopt it as the
new shell rather than reverting to the older layout, then re-apply the fixes.

## A snapshot committed as the live page

The failure that looks like a working deployment: a captured export gets committed
into the repo and the server serves it at `/` via `include_str!` as if it were the
real HUD. The page renders its panels and title, so the install looks successful,
while every live call is answered by the fetch shim — chat reports
`offline snapshot has no data for <endpoint>` for endpoints the backend answers
200 on, and `captured_from` metadata points at the machine it was captured on.

Diagnose before touching anything:

```bash
grep -nE 'zeon-snapshot|captured_from|__realFetch|offline snapshot' <served-asset>
git log --oneline -S 'zeon-snapshot' -- <served-asset>   # which commit shipped it
```

Fix by stripping the snapshot machinery, not by rebuilding the page:

1. Remove the `<script type="application/json" id="zeon-snapshot">` block, the
   shim `<script>` that overrides `window.fetch`, the snapshot banner, and the
   `SNAPSHOT` badge element.
2. The remaining app code already uses relative same-origin `fetch` — removing
   the shim restores live mode; do not add a protocol gate where no offline mode
   must survive.
3. Rebuild (the asset is `include_str!`-embedded — an edit without a rebuild
   changes nothing) and restart the service.
4. Verify the **served** bytes, not the file: `curl -sk <url>/ | grep -cE
   'zeon-snapshot|__realFetch|offline snapshot'` must be 0, then exercise the
   endpoint the page could not reach before (e.g. POST `/v1/chat`) and confirm
   the error is now a server/provider error, not a shim rejection.

A snapshot is a review/offline artifact, never the production root page. If an
export must be committed, keep the protocol-gated shim from *Two modes* above so
served copies are live; if it was captured from an old machine, strip it before
committing.

## Pitfalls

- **A banner strip that runs before the element exists does nothing, silently.** A
shim script sits near the top of the document while the banner is far below it, so
`getElementById` returns `null` and the removal is a no-op that looks like a
logic error. Defer to `DOMContentLoaded` (or check `document.readyState`) and then
re-verify in the browser — "I wrote the removal" and "the banner is gone" are
different claims, and only the second one is evidence.
- **Rendering the whole body text is the fastest way to learn what a file is.**
Strip `<script>` and `<style>`, collapse whitespace, and read the first kilobyte:
panel names, banner text, and empty-state strings identify both the feature set and
whether it carries real data.
- **An export edited by an external agent does not flow back.** Treat the returned
file as a design surface and port the accepted changes into the real assets; do
not make the export the source of truth.
