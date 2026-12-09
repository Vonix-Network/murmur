# Rendering and measuring a Zeon surface

A stylesheet states intent. Only the rendered box says what the operator sees.
Every layout defect found in the last pass was invisible in the CSS and obvious in
the geometry. **Never report on a UI from source; render it and measure it.**

## The measurement loop

`scripts/measure-rendered-ui.py` drives headless Chrome over a raw CDP socket (no
third-party dependency) and prints, per probed selector, the box and the computed
properties that decide layout:

```
python3 measure-rendered-ui.py <file-or-url> --hash '#providers' --width 1440
```

It reports `MISSING` for an absent selector, and flags an element whose box is
`0x0` or `display:none` as NOT VISIBLE. That distinction matters: `MISSING` means
the page never mounted, NOT VISIBLE means it mounted and the element is genuinely
hidden — two different bugs that a screenshot alone cannot tell apart.

Measure at **1440 / 1024 / 900** wide. 900 is the console's own breakpoint, so the
narrow run is where a single-column rule proves itself.

Before diagnosing a layout from numbers, confirm the page mounted at all:

```js
JSON.stringify({views: [...document.querySelectorAll('[data-ms-view]')]
  .map(v => v.getAttribute('data-ms-view')),
  api: typeof window.ZeonApi, nav: !!document.getElementById('ms-set-nav')})
```

`views` present with every `typeof` undefined means the scripts never ran — look
for a CSP refusal, not a layout bug.

## The three defect classes to probe for

All three shipped, all three were invisible in the stylesheet.

1. **A row-shaped flex basis leaking into a column parent.** The shared input rule
   `flex: 1 1 14rem` is a *width* in a row and a *height* in a column: every field
   in a column-flex form rendered as a tall box that read as a textarea. When a
   primitive is reused under a different `flex-direction`, reset the basis
   explicitly (`flex: none; width: 100%`) at the new call site.
2. **A class that out-ranks `[hidden]`.** The user-agent `[hidden]` rule loses to
   any author rule that sets `display`, so `.ms-btn { display: inline-block }`
   painted a button the code had hidden — a Cancel control showing on a form that
   was not editing. One authoritative rule fixes the whole class:
   `[hidden] { display: none !important; }`. Prefer it over sprinkling
   `.thing[hidden]` overrides per component.
3. **A grid declared against the window instead of the container.** A 3-column
   grid inside a ~226px column (a 420px pane minus a 128px section nav) produced
   67px-wide fields with ragged baselines. The constraint is the *container*, so
   declare one column and only add columns behind a width the container can
   actually reach. Ask "how wide is the box this form lives in", measure it, and
   size from that — never from the viewport.

Related, and the same root cause as (3): a reading measure is not a workspace
width. `.ms-view` caps at 900px, which is right for a transcript and wrong for a
two-column settings surface — it squeezed the panel column and left a third of a
1440px window empty. Override the cap for the surface that is a workspace, the way
the office views already do.

## Building a self-contained page for review or offline evidence

`scripts/build-review-bundle.py` inlines a page's `/ui/` assets into one file:
`<link href="/ui/x.css">` becomes `<style>`, `<script src="/ui/x.js">` becomes
`<script>`. The result has zero external references and opens from `file://`.

Two things make the bundle actually render, and skipping either produces a blank
page that looks like a layout catastrophe:

* **The CSP meta must be dropped, and the reason recorded in the file.** The
dashboard ships `script-src 'self'`, which correctly refuses an inline script —
and inlining the modules is the whole point of the bundle. A review file is not
served by the console, so the meta is removed and a comment says so; the header
the server sends stays in force on the real routes. Do not add inline `onclick=`
handlers to a bundle page, which would fail on the real page.
* **The API reads need a fixture, injected before any page script.** Under
`file://` every `/api/*` read fails and the shell mounts empty. A fixture that
answers the reads with representative data (and refuses writes with the server's
own envelope shape, so a reviewer clicking Save sees the refusal path rather than
a fake success) makes the real states render. Mark it visibly on the page — a
footer bar reading REVIEW BUNDLE, fixtures, read-only — so a fixture value is
never mistaken for live data.

## Proving a fix against the deployed surface, not just the bundle

A bundle measures the source; the deploy is what the owner sees. After deploying,
repeat the measurement against the live URL with the bearer header:

```python
s.call('Network.setExtraHTTPHeaders', {'headers': {'Authorization': 'Bearer ' + token}})
s.call('Security.setIgnoreCertificateErrors', {'ignore': True})
s.call('Page.navigate', {'url': 'https://<bind>/#providers'})
```

The numbers must match the bundle's. Equal numbers are the proof that the build
shipped the CSS you fixed; a mismatch means the deployed binary predates the
commit — check `sha256` of `/proc/<MainPID>/exe` against the build.

## What to record in a report

Per-layout fixes, report the element box sizes at each width tested. "Looks
better" is not evidence and the owner will not accept it. A useful line reads:
`grid 958px, three 310x28 fields per row at 1440; 798px single column at 900`.
