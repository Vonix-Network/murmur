# Importing a design system, a theme kit, or a self-contained component into an app with a strict CSP

Use when the owner supplies a template zip, a theme kit, or a standalone HTML
"component" (a chart, a dashboard card) and says "install this" / "use this graph" /
"this is Dashboard Theme 2".

Three distinct asks hide behind that phrasing, and doing the wrong one wastes a rewrite:

| Owner says | They mean |
|---|---|
| "theme N" / "use this kit's look" | A **complete theme**: every component restyled per the kit's system |
| "the **actual** template" | The kit's **markup and stylesheets**, not our class names painted with its colours |
| "import exactly as it is" | The component's markup, CSS and JS byte-identical; only delivery may change |

The distinguishing test is what happens when you count selectors: a theme that redefines
170 rules while the incumbent sheet still owns 208 untouched is an override, not a theme,
and the owner sees the old typography and spacing showing through.

## Measure the CSP before deciding what must change

The instinct is "our policy blocks this, so reroute the asset". Half of that is wrong.
Probe what is actually gated rather than reasoning from the directive names:

```python
# serve a page behind `default-src 'self'; style-src 'self'; script-src 'self'`
# then read computed styles for each construction method
print(ws.eval("""JSON.stringify({
  inline_style_element: getComputedStyle(el_a).color,   # blocked -> rgb(0,0,0)
  style_attribute:      getComputedStyle(el_b).color,   # blocked -> rgb(0,0,0)
  innerHTML_style_attr: getComputedStyle(el_c).color,   # blocked -> rgb(0,0,0)
  cssom_el_style:       getComputedStyle(el_d).color,   # WORKS   -> the real colour
  setAttribute_style:   getComputedStyle(el_e).color    # WORKS   -> the real colour
})"""))
```

Observed result under `style-src 'self'`:

| Construction | Allowed |
|---|---|
| inline `<style>` block | no |
| `style="…"` attribute in markup or via `innerHTML` | no |
| `el.style.prop = value` (CSSOM) | **yes** |
| `el.setAttribute('style', …)` | **yes** |
| `<link rel=stylesheet href="/local.css">` | yes |

That distinction is why a richly styled component often imports with **zero logic
changes**: charts typically recolour themselves through the CSSOM (series colours, bar
widths, opacity), which the policy does not gate. Only the following genuinely need
replacement:

1. a CDN script (Tailwind, chart libs) — download and vendor it, or compile it
2. Google Fonts `@import` / `<link>` — self-host the woff2 files
3. inline `<style>` — move verbatim to an external sheet
4. inline `<script>` — move verbatim to an external file

State this in the report as *delivery changes only, no logic changed*, and say which
mechanism made the logic unnecessary to touch.

## Compile, do not ship the JIT

A Tailwind CDN `<script>` is a browser-side compiler: ~100 KB downloaded and executed on
every page load to generate the handful of utilities the component uses. Build a static
sheet once instead — it is smaller, faster, and CSP-clean.

```bash
mkdir -p /tmp/twbuild && cd /tmp/twbuild
npm install --silent tailwindcss@3
# content points at the component's own HTML so only used utilities are emitted
cat > tailwind.config.js <<'EOF'
module.exports = { darkMode: 'class', content: ['./src.html'], theme: { extend: {} }, plugins: [] };
EOF
printf '@tailwind base;\n@tailwind components;\n@tailwind utilities;\n' > in.css
./node_modules/.bin/tailwindcss -c tailwind.config.js -i in.css -o out.css --minify
```

A component using ~60 utilities compiles to roughly 23 KB against ~100 KB+ of JIT. Commit
the config beside the output with the reason, so a future edit to the component can be
recompiled rather than hand-patched.

## Self-host the fonts (CSP blocks the CDN)

```bash
curl -s -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 \
  (KHTML, like Gecko) Chrome/120.0 Safari/537.36" \
  "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" -o Inter.css
```

Two traps:

- **Use a modern desktop UA or you get TTF, not woff2.** A bare `curl` UA is served
  TrueType fallbacks — roughly 3x the bytes.
- **Keep only the `latin` subset.** The response contains one `@font-face` per subset per
  weight (latin, latin-ext, cyrillic, greek…). Splitting on the `/* subset */` comments and
  keeping `latin` gives ~48 KB for four Inter weights instead of several hundred.

```python
parts = re.split(r'/\*\s*([a-z0-9-]+)\s*\*/', css)
for i in range(1, len(parts) - 1, 2):
    if parts[i].strip() != 'latin':
        continue
    w = re.search(r'font-weight:\s*(\d+)', parts[i + 1])
    u = re.search(r'url\((https://[^)]+\.woff2)\)', parts[i + 1])
```

Serve them with `font/woff2` and a long immutable cache. Add `@font-face` blocks to the
component's own sheet pointing at `/fonts/<name>-<weight>.woff2`.

## Mounting: order matters twice

1. **The stylesheets must load before the markup is measured.** Inject the component's
   `<link>` tags in the page head, not inside the mount point.
2. **The script must run after its markup exists.** A component authored as a standalone
   page initialises on `DOMContentLoaded`. A dynamically appended `<script>` executes after
   that event has already fired, so every `getElementById` returns null and nothing renders.
   Fetch the HTML fragment, insert it, then append the script and re-dispatch the event:

```js
fetch('/telemetry/component.html').then(r => r.text()).then(html => {
  mount.innerHTML = html;
  const s = document.createElement('script');
  s.src = '/telemetry/component.js';
  s.onload = () => {
    if (document.readyState !== 'loading') window.dispatchEvent(new Event('DOMContentLoaded'));
  };
  document.body.appendChild(s);
});
```

Serving the markup as its own fragment route keeps the component a unit — HTML, CSS and JS
can be swapped wholesale without touching the app shell.

## Accept only preview, never acceptance

Render it standalone **first**, behind the exact production policy, before wiring it in:

- a local harness server that sets the real `Content-Security-Policy` header
- inline the component's own CSS/JS files (not the CDN originals) into the harness
- assert the render: path count, row count, legend count, KPI text, resolved font family

```python
harness_ok = ws.eval("""JSON.stringify({
  paths: document.querySelectorAll('#chart path').length,
  rows:  document.querySelectorAll('#table tr').length,
  font:  getComputedStyle(document.querySelector('svg text')).fontFamily.split(',')[0]
})""")
```

A failure here is attributable to the component; a failure inside the dashboard is not.
Then mount it in the real route and assert again, plus exercise every control (layout
modes, curve styles, zoom, row isolation) so you know the wiring survived the move.

## Replacing authored sample data with live data

Imported components frequently ship with a transcribed dataset from a screenshot (the
comments even narrate the intended story). Rendering that under a "LIVE STREAM" badge is
the single worst outcome available — a fabricated curve indistinguishable from a real one.

Keep the change **surgical**: find the authoring-time constants (`RAW_SERIES`,
`BUCKET_COUNT`, `SERVERS`, `BUCKETS`, `END_TIME`) and make only those mutable, filled from
the API before first render. Everything downstream that reads those names — the whole
chart engine, layouts, spline maths, minimap brush, callouts — then works untouched. Report
it that way: *N lines of engine unchanged*.

Data rules that matter:

- **Preserve `null` as a gap.** A server not logging in a bucket must draw a gap; coercing
  to `0` claims an empty server instead of missing data. That distinction is usually why the
  source data used null.
- **Never substitute a sample on fetch failure.** Leave the chart empty and put the reason
  in the subtitle. An honest gap beats a fake curve.
- **Derive the labels from the payload**: bucket resolution, bucket count, fleet size, and
  any "servers spun up" counter — none of them should stay hardcoded to the sample's
  numbers.
- **Stamp those labels inside the render function, not at module scope.** Module-scope code
  runs once before the first fetch resolves and freezes `0 SERVERS` permanently while the
  chart beside it is correct.
- **De-duplicate the theme toggle.** An imported component often carries its own
  dark/light button; if your app also manages a theme class on `<html>`, the two fight.
  Make the component's toggle reflect and delegate to the app's theme API instead.

Cross-check the render against the API before claiming success: read the peak value and the
bucket count out of the endpoint, then assert the chart reports the same numbers.

## Verify with the serving headers, not a curl of the HTML

`curl -sI https://host/ | grep -i content-security` confirms the policy; computed styles
from a real browser session confirm the component works under it. A page can return 200 with
correct markup and render unstyled because a stylesheet was blocked.
