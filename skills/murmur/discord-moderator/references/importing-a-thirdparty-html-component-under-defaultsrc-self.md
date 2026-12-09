<!-- part of the murmur merged skill 'discord-moderator' (cluster OC8); extracted verbatim from the merged body for on-demand loading -->

## Importing a third-party HTML component under `default-src 'self'`

The owner supplies a standalone dashboard (Tailwind CDN, Google Fonts, inline
`<style>`, inline `<script>`) and asks for it "exactly as it is". Four of those are
blocked. The instinct — relax the CSP — is wrong; see the owner rule in SKILL.md.

### Measure what the policy actually permits before designing around it

Do not reason from the spec. Serve a page behind the exact production header and
read computed styles back. Measured result on `style-src 'self'` with no
`'unsafe-inline'`:

| Mechanism | Result |
|---|---|
| inline `<style>` element | **blocked** (computed colour stayed default) |
| `style="…"` attribute in markup | **blocked** |
| style attribute injected via `innerHTML` | **blocked** |
| `el.style.color = …` (CSSOM) | **works** |
| `el.setAttribute('style', …)` | **works** |

That last pair is what makes "import exactly as is" achievable: a component whose
dynamic colouring writes through the CSSOM needs **zero logic changes**. Count the
`style=` usages, then check whether they are string-built HTML (blocked, must
convert) or property writes (fine). `scripts/csp_capability_probe.py` reproduces the
measurement.

### The four substitutions that are delivery-only

| Original | Replacement |
|---|---|
| `<script src="cdn.tailwindcss.com">` | compile once to static CSS of the used utilities |
| `@import url('fonts.googleapis.com…')` | self-host the woff2 faces |
| inline `<style>` | external stylesheet from our origin |
| inline `<script>` | external JS from our origin |

None of these touch component logic, and the result is **faster** than the original:
the Tailwind CDN ships a runtime JIT compiler and compiles on every page load; a
compiled sheet for the classes actually used was **23KB**.

Compiling Tailwind for a single component:

```bash
npm install tailwindcss@3
# config: darkMode:'class', content:[the component html], theme.extend for custom
# fontFamily/colors the file declares in its tailwind.config block
npx tailwindcss -c tailwind.config.js -i in.css -o out.css --minify
```

Commit the config beside the output with the reason, so a future edit to the
component is recompiled rather than hand-patched.

### Self-hosting Google fonts correctly

A browser UA string determines the format served. A generic curl UA returns `.ttf`
and often a **1716-byte placeholder** rather than a real face — check the byte size.
Use a modern Chrome UA to get `.woff2`, then keep only the `latin` subset block
(latin-ext roughly doubles the bytes for an English UI).

The CSS splits blocks by subset comment; parse it that way rather than taking the
first URL per weight:

```python
parts = re.split(r'/\*\s*([a-z-]+)\s*\*/', css)
# parts[1::2] = subset names, parts[2::2] = their blocks
```

Load-order note: an `@font-face` in the base theme and the same family declared in
an imported component are independent. Put the faces with the component's CSS so it
works whether or not the console theme loads.

### Mounting a component that self-initialises

A component authored as a standalone page usually ends with
`window.addEventListener('DOMContentLoaded', init)`. Injecting its markup later and
appending its `<script>` means that event **has already fired**, so `init` never runs
and every `getElementById` is null. Fetch the fragment, insert it, then load the
script and re-dispatch the event:

```js
mount.innerHTML = await (await fetch('/component.html')).text();
const s = document.createElement('script');
s.src = '/component.js';
s.onload = () => {
  if (document.readyState !== 'loading') window.dispatchEvent(new Event('DOMContentLoaded'));
};
document.body.appendChild(s);
```

Serve the component as three separate assets (`.html` fragment, `.css`, `.js`) so it
stays a unit that can be replaced wholesale without touching the dashboard shell.

### Verify inside the real page, under the real headers

A standalone harness proves the component works; it does not prove it works inside
the console. Assert after mounting in `/control`: the chart renders its expected path
count, the legend and KPIs populate, both fonts resolve, and every toolbar mode
(layouts, curve styles, isolation) still responds.
