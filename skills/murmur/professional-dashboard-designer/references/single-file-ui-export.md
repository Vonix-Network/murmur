# Exporting a live dashboard to one self-contained HTML file

Use when the owner wants to hand a running UI to someone else — a web agent that will
edit it, a reviewer without access to the repo, an attachment in chat — and a served
page plus a dev server is not a deliverable.

The export is a **snapshot**, never a substitute deployment. Two things make it honest:
its data is captured data, and the artifact says so on its own face.

## Why a build step, not a manual copy-paste

Inlining by hand drifts the first time anyone edits a source file. Write a small script
that reads the real tree and emits the file, so regenerating costs one command and the
export cannot silently lag the product.

```python
# 1. read the page
html = (HERE / 'index.html').read_text()
# 2. replace every <link rel=stylesheet href="/x.css"> with <style>…</style>
# 3. delete every <script src="/x.js"> and append all bodies inline, in load order
# 4. inject a JSON snapshot block + a fetch shim before the first script
# 5. append an honest banner
OUT.write_text(html)
```

Preserve **load order**. Module order is a real dependency graph: engine files that
define globals must land before the shell script that reads them, and a renderer must
land before whatever consumes its namespace.

## Two defects that make the export silently wrong

### A literal `</script>` inside a JS string closes the tag early

Any injected script body containing `</script>` — in a string, a template literal, a
regex — terminates the `<script>` element mid-file. The rest of that file becomes visible
text and the page renders a wall of source. Escape before writing:

```python
src = src.replace('</script>', '<\\/script>')
```

Do the same for any JSON payload embedded in a `<script type="application/json">` block,
or a string value containing `</` truncates the document.

### A live fetch layer in a `file://` page fails every panel

Every `/api/*` call resolves against `file://` and fails, so every panel renders its
empty or error state and the export looks broken rather than static. Snapshot the
endpoints the page actually reads and serve them from an embedded map:

```js
var snapshot = JSON.parse(document.getElementById('snap').textContent);
window.fetch = function (input) {
  var path = new URL(typeof input === 'string' ? input : input.url, location.href).pathname;
  var hit = snapshot[path];
  if (hit) return Promise.resolve(new Response(JSON.stringify(hit), { status: 200,
    headers: { 'content-type': 'application/json' } }));
  return Promise.reject(new Error('offline snapshot has no data for ' + path));
};
```

Reject loudly for a missing path. Resolving to `{}` turns "this endpoint was not
captured" into "this feature returned nothing", which is a false claim about the
product rather than a gap in the export.

Enumerate the endpoints by grepping the shell for its fetch calls rather than listing
them by memory — a missed route is a panel that renders empty in the handoff file and
looks like a bug to whoever opens it.

## A static export that looks live is a lie by layout

Add a visible marker stating what the file is:

```text
STATIC SNAPSHOT · 2026-01-01 12:00:00Z · panels show captured data · live input unavailable
```

Also state it in a `__meta` block inside the payload — capture source, capture time, and
the sentence that streaming and input are unavailable. A reviewer who cannot tell a
snapshot from a deployment will file the frozen numbers as a defect, and an owner who
forwards it will be accused of shipping mock data.

## Verification before handing it over

Open the file from `file://` in a real browser and assert, in this order:

1. **No external references remain** — `document.querySelectorAll('script[src],link[href]').length === 0`.
   One survivor means a CDN font or a stray module is still remote, and the file breaks
   the moment it is opened offline.
2. **The interactive parts still work** — open a canvas panel and confirm it paints
   (screenshot analysis, not `readPixels`), so the receiver gets a working artifact to
   edit rather than a dead mockup.
3. **The snapshot shim answers** — a panel whose endpoint was captured shows its data;
   confirm the note or counter reflects the captured values, not zeros.
4. **No console errors** from the shim on first paint.

## Say plainly that the export is one-way

Edits made to the generated file do not flow back to the source tree. State this in the
handoff: the receiver can prototype freely, and any change worth keeping must be ported
into the real source by whoever owns it. An export that is mistaken for the codebase
produces work that silently evaporates.

Regenerating overwrites it. If a receiver has been editing the file, re-capture to a new
filename rather than clobbering their copy.
