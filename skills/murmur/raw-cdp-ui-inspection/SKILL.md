---
name: raw-cdp-ui-inspection
description: Drive and measure a UI over raw CDP with no extra deps.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/raw-cdp-ui-inspection sha256:b5d79c437f3be5ae; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Raw CDP UI inspection

## When to Use

Use when a UI must be measured or driven in a real browser and no automation library is
available — no Playwright, no Puppeteer. Also use it the moment a "visual QA unavailable"
caveat is about to be written; that caveat is usually wrong.

Making it work needs a browser binary, not a library. If the harness exits with a message
like `NO_WEBSOCKET` or refuses to connect, the fault is in the harness (an external import,
a missing binary, a stolen debug port) — fix the harness and continue. A CDP probe that dies
before it attaches has produced no evidence either way about the product.

Triggering situations: verifying overflow or focus on a served candidate, checking whether
a console actually fetched its data, driving SPA navigation, reading canvas state, or any
moment a worker's self-report needs independent browser evidence.

A minimal CDP client is ~90 lines of stdlib Python and makes every hard visual gate
measurable. The absence of an automation library is not the absence of a browser.

## The client

The working implementation lives at `scripts/cdp.py` in this skill. Copy it into scratch and
import it. It resolves the browser itself (`google-chrome` on a desktop distro is the common
case; stock `chromium` often is not installed — pass `binary=` to force one). It provides
`open_page() -> (proc, ws)` where `ws` has:

```python
ws.call('Emulation.setDeviceMetricsOverride',
        {'width': 1440, 'height': 900, 'deviceScaleFactor': 1, 'mobile': False})
ws.call('Page.enable')
ws.call('Page.navigate', {'url': url})
# Poll for app readiness and a pane-specific render marker; see Navigation below.
ws.eval(EXPR)                     # returns the value already unwrapped
ws.js(EXPR)                       # JSON.stringify(...) in the page, parsed here
ws.shot('out.png')                # capture to file
```

It launches headless Chrome with a **fresh temp `--user-data-dir`** (without one, an
already-running Chrome ignores `--remote-debugging-port` and you attach to nothing or to the
user's live profile) and terminates it afterwards. It asserts `101` on the upgrade, and
answers PING frames — a client that reads a bare length without the opcode mis-parses the
first control frame and wedges.

`ws.call` returns the `result` object **already unwrapped**, so read `r['data']`, not
`r['result']['data']`. Getting this wrong throws `KeyError: 'result'` at the screenshot step
after a probe run that otherwise looked successful.

Keep the harness's own eval helper tolerant: an expression that returns a number or boolean
is not JSON text, so a helper that unconditionally does `json.loads(value)` raises
`TypeError` mid-run and discards the measurements already collected.

## What it makes measurable

Set device metrics *before* navigating, and one client can sweep the whole matrix
(1440/768/390) in a single pass. Useful probes:

- **Overflow and classified overhang** — `scrollWidth - clientWidth`, then walk every
  element and classify each one whose right edge exceeds the viewport by checking ancestors
  for `overflow-x: auto|scroll`. Element-level overflow is invisible to the page-level
  number.
- **Focus rings, correctly** — see the trap below.
- **Panel/screen content and state** — `innerText.length`, visibility via `offsetParent`,
  canvas/svg counts, whether header fields are actually populated.
- **Navigation** — enumerate real controls and stable pane IDs from the rendered shell. Wait for app boot before clicking the first tab: server-rendered controls can be visible before listeners attach. Click the real control, then assert selection, pane visibility and a pane-specific data or terminal-state marker before taking its screenshot. A visible shell or `Loading…` is not loaded settings. If the first click is lost, retry just the missed pane after readiness and retain already-verified frames.
- **A control can carry two listeners and the second one silently wins.** When a click appears to do nothing (or "reverts"), do not conclude the handler is absent: subscribe to `Page.frameNavigated` / `Page.loadEventFired` before clicking and log the URL sequence with timestamps. A tab-switch handler followed by a navigation handler shows up as `tab=overview` before and after a login detour — proof of a double binding, not a race. Confirm in source by searching the same element id across all listener registrations.
- **Test navigation in the state the owner will use.** A hidden signed-out control and a visible signed-in control can share an id and different handlers; a signed-out click proves nothing about the signed-in path. Re-run the same click probe authenticated, and report the authenticated result.
- **Read the tab state from the DOM, not from the click.** After a click, assert the selected tab/pane attribute and pane visibility in the same eval; a screenshot alone cannot distinguish "switched then navigated away" from "never switched".
- **Fetch auditing** — monkey-patch `window.fetch` in a `Runtime.evaluate` *before*
  navigation to log every URL the app requests, which catches a UI that renders but never
  calls its API.
- **Error capture** — install `window.addEventListener('error'|'unhandledrejection')`
  handlers pre-navigation to separate "threw" from "silently did nothing".

## Measuring text contrast — same session, or the numbers are fiction

Contrast is the one visual gate that looks objective and is trivially wrong. Three
consecutive LOW verdicts were reported against text that measured 16.7:1 once the harness
was fixed, and each broken version of the harness "worked" — it produced plausible ratios.

**Take the screenshot from the same CDP session that produced the element rects.** A
separate `--screenshot` launch is a different paint (often after a later reflow), so
`getBoundingClientRect()` coordinates from one run land on the wrong pixels in the other,
and you measure background art while reporting a text finding. Sequence inside ONE client:

```python
r = c.call("Runtime.evaluate", expression=EXPR_WITH_RECTS, returnByValue=True)
shot = c.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
```

**A region containing background art has no "text colour" to threshold.** The glyphs are
neither the brightest pixels (a bright highlight in the artwork is brighter) nor the mean.
Use a distribution and report both ends:

```python
lums = sorted(rel_lum(p) for p in region_pixels)
bg = lums[int(len(lums) * 0.35)]    # dominant dark mass behind the text
fg = lums[int(len(lums) * 0.998)]   # top of the distribution = antialiased glyph cores
ratio = (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)
```

A 96th-percentile `fg` badly under-reads small text: an 11–14px glyph occupies few pixels,
so a coarse percentile returns an edge pixel and reports ~1.5:1 on genuinely white-on-black
text. Go to ~99.8. If a ratio still looks impossible, suspect the region coordinates before
touching the CSS.

**Never fix CSS from a LOW verdict until the harness has passed one known-good element.**
Pick something unambiguously white-on-near-black (a heading over the scrim), measure it, and
require a high ratio. If that reads LOW too, the harness is broken and every other finding
in the batch is unsupported — retract them rather than "fixing" correct CSS. `scripts/
measure-contrast.py` runs the whole procedure: rects, same-session capture, percentile
spread, per-element PASS/LOW, consolidated failure list.

**Report the measured ratio beside each claim, with viewport and font-size.** "credit
1.61:1 → 13.29:1 at 0.74rem/1440" is auditable; "contrast looks fine" is not, and a ratio
without its size cannot distinguish a real defect from a thin-glyph sampling artefact.

## A 200 does not mean the browser applied the asset

Before judging any rendering, confirm each sub-resource was served with a content type the
browser will execute or apply. A style/script route that answers `200 text/html` is
**MIME-blocked**: the document loads, every HTTP check passes, and the page paints as raw
unstyled markup — which reads as "no CSS written" when the CSS is fine.

```bash
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:PORT/styles.css
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:PORT/app.js
```

Expect `text/css` and `application/javascript`. In a hand-rolled static handler this means
setting the header per route, not returning one shared `Html()` response type for every file:

```rust
async fn styles_css() -> impl IntoResponse {
    ([(header::CONTENT_TYPE, "text/css; charset=utf-8")], include_str!("../web/styles.css"))
}
```

Corroborate in the browser, since the symptom is identical to a CSS selector bug:
`document.styleSheets.length` (0 when blocked) and a readable `cssRules.length` on the first
sheet. A stylesheet that loaded usually exposes rules; a blocked one does not.

## Driving a desktop app (Electron) over CDP

A packaged Electron app is a Chromium page, so the same client works — but two launch rules
differ from a browser:

- **`--remote-debugging-port` must be on the original launch.** There is no way to attach a
debugger to an already-running window, and relaunching destroys the user's session and state. If
  the app is already up without the flag, start your own isolated instance rather than restarting
  theirs.
- **`--disable-gpu` is not enough for a software GL stack in an app.** In a browser it falls back
  to SwiftShader; in a GPU-hosted app shell it can leave the page with `Error creating WebGL
  context`, after which the app never finishes booting — which reads as "the app is broken" when
  the launch flags are the fault. Use the ANGLE/SwiftShader set instead:
  `--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --disable-vulkan` (add
  `--no-sandbox` in a container/CI). Treat a boot that stops at a WebGL error as a harness problem
  and fix the flags before reporting anything about the product.
- **Keep the window off the user's display** with `xvfb-run -a --server-args="-screen 0 WxHx24"`,
  and extract an AppImage (`--appimage-extract`) when you need to control flags on one.

Electron also puts app-internal objects on `window`, so a probe can read application state
directly (`StateMemory.*` for persisted settings, the plugin/extension registry) instead of
inferring it from DOM.

## A canonical view can hide the third dimension

Before reporting "it rendered" or "it did not render" from one capture, ask whether the view is
**degenerate for the object's symmetry**. A cube photographed on a front orthographic axis IS a
square — correct, fully shaded, and indistinguishable from a flat plane. Two of three captures in
one session returned exactly that, and a vision pass confidently called the correct render a
"flat 2D shape with no volume", which reads as a broken renderer.

Resolve it by geometry, not by re-asking the model:

- Move the camera to an off-axis position (`[14, 11, -16]` against target `[0, 2, 0]` is a
  reliable three-quarter view for a small object) and re-capture. Three differently shaded faces
  is the proof of volume.
- A named camera preset may not move anything — verify the camera actually changed (`looking_at`
  or the returned position) instead of trusting a `preset:` name.
- When a vision verdict contradicts the geometry you requested, the requested geometry wins; say
  the view was degenerate rather than accepting "nothing rendered".

## Pitfalls

- **A page whose content exceeds the fold but whose `scrollHeight` equals the viewport is
  scroll-TRAPPED, not compact.** After measuring element rects, run the scroll probe before
  concluding any layout is fine. A page with `scroll-behavior: smooth` scrolls asynchronously, so the
  read below returns `scrollY: 0` even when the page can scroll. Check
  `getComputedStyle(document.documentElement).scrollBehavior` first; if it is `smooth`, wait about 1.5 s
  between the scroll and the read (measured: immediate read 0, after the wait 4785 px). Run:

```js
window.scrollTo(0, 1e6);
JSON.stringify({ scrollY: window.scrollY,
                 docSH: document.documentElement.scrollHeight,
                 vpH: innerHeight,
                 contentBottom: Math.round(document.querySelector('.last-section').getBoundingClientRect().bottom) });
```

  `scrollY: 0` with a `contentBottom` well past `vpH` means an ancestor has `overflow: hidden`
  and every element below the fold is unreachable — **zero rect overlaps will be reported while
  290px of the page is invisible**. The usual cause is a `html, body { overflow: hidden }`
  rule added for one fixed fullscreen view (a picker, a canvas app) that now applies to every
  page in the origin. Scope the trap to that view's own body class. A pure overlap sweep cannot
  find this defect; only the scroll probe can.

- **A shared chrome class carrying `position: fixed` will be positioned by its own `top/left/right`
  when reused in a normal-flow context.** `.hud { position: fixed; top: 20px; left: 44px; right: 44px }`
  reused as a page's top bar and overridden with only `position: relative` leaves the offsets in
  force, so the bar drops onto the content beneath it — measured as a real overlap against the
  sidebar. When reusing such a class in flow, clear the axes explicitly (`top: auto; left: auto;
  right: auto`) in the override, and check the inherited offsets rather than assuming the
  `position` change reset them.

- **`[hidden]` loses to any component rule that sets `display`.** `.btn { display: inline-flex }`
  outranks the UA `[hidden] { display: none }`, so a control the app marked hidden still renders —
  leaked placeholder buttons are the visible symptom. Add a global `[hidden] { display: none
  !important }` guard, and assert it in the probe rather than trusting the attribute:

```js
[...document.querySelectorAll('[hidden]')]
  .map(e => [e.id, getComputedStyle(e).display])
  .filter(([, d]) => d !== 'none');   // must be empty
```

- **A clean overflow sweep is not a layout verdict.** Responsive probes that measure
  `scrollWidth - clientWidth`, edge clipping, and per-element overhang all pass on a page
  whose composition is wrong — a single-column stack on a tall tablet leaves a dead void
  below the content, and nothing overflows to report it. When the question is "does this
  look finished", measure emptiness explicitly (viewport height minus the lowest content
  edge, and the transcript/panel's fill fraction of its container) and get one independent
  visual read of the screenshots. Programmatic gates prove nothing is broken; only looking
  proves nothing is missing.
- **A probe that parses its own eval result must tolerate non-JSON returns.** Expressions
  returning a number or boolean hand back a Python `int`/`bool`; an unconditional
  `json.loads()` raises `TypeError` and throws away every measurement collected so far in
  the run. Branch on the type.
- **Take screenshot bytes from the unwrapped call result.** `ws.call` returns `result`, so
  the payload is `['data']`. `['result']['data']` raises `KeyError` after the probe work is
  already done.
- **When two probes in a row report the feature is missing, suspect the harness before the
  product.** This session produced five consecutive false negatives — an auth redirect, a wrong
  prototype's value setter, a control that had changed role, the wrong storage API, and a
  guessed selector — each of which looked like a defect and none of which was one. The signal is
  the *pattern*, not any single result: a real product defect rarely appears as "the page did
  nothing at all" across unrelated features. Before writing a second finding, re-read the app's
  own source for the control, container, key, or route you are probing, and confirm the harness
  can see it at all. A cluster of total failures is a harness bug until proven otherwise, and
  reporting them costs far more trust than the delay.

- **A headless rAF counter measures the compositor, so an idle tab reads ~1-3 fps on a
  perfectly healthy render loop.** Headless Chrome only ticks `requestAnimationFrame` when
  the page actually composites; a backgrounded or occluded tab advances almost never. Two
  launches in a row reported 7 frames and then 0 fps over 2s for a scene that was rendering
  correctly. Do not chase the flag order — measure throughput over **forced composites**:
  loop `Page.captureScreenshot` a handful of times with a delay between, and assert the
  frame-counter delta. Six captures at ~450 ms spacing moving the counter ~34 frames
  proves the loop renders on demand. Space captures generously on a heavy scene (shadowed
  ~780-mesh worlds): 180 ms apart starves the queue and `Page.captureScreenshot` times out
  after 30 s. Pair the counter with real renderer stats (`renderer.info.render.calls`,
  `.triangles`) so the claim is "it is drawing", not "a number went up".

- **A frame-rate check is invalid on a machine that is already saturated.** `load average
  10.4` from unrelated OCR builds and a Minecraft server made every screenshot time out and
  every fps figure meaningless. Read `uptime` before diagnosing a capture failure, and
  report a load-contended measurement as unavailable rather than as a product defect.

- **Attribute console errors to the page's origin before calling them page errors.** CDP
  `Log.entryAdded` and `Runtime.exceptionThrown` arrive from *every* target in the browser
  process, including extension background pages. A Chrome extension in the test profile
  emitted `script-src 'self'` CSP violations and a Cloudflare-beacon block for a page that
  served no CSP header at all, which reads as "the candidate violates its own policy".
  Filter each entry by its `url` against the origin under test (`!url ||
  url.startsWith(origin) || data: || blob:`), and confirm the served headers with `curl -sI`
  to see that no CSP exists. Also check `/json/list`: an
  `chrome-extension://` background page in the target list is the tell.

- **Check the WebGL renderer before trusting any frame-rate number.** A headless Chromium
  with `--disable-gpu` falls back to a **software** rasteriser (`SwiftShader`, `ANGLE ...
  SwiftShader`, `llvmpipe`). Everything renders correctly, it is just roughly an order of
  magnitude slower on fill-heavy content. Read it explicitly and quote it beside any FPS
  figure, or a hardware benchmark silently becomes a software one:

```js
const gl = document.querySelector('canvas').getContext('webgl');
const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
const renderer = dbg ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)) : '';
/software|swiftshader|llvmpipe|basic render/i.test(renderer);
```

  This is also the correct production input: a page that detects a software rasteriser at
  startup can lower its particle/draw count instead of stuttering. Report the software FPS
  as a **floor**, never as what the owner's GPU will do.
- **Measure a frame rate with a global counter, not an async IIFE.** An
  `awaitPromise`-evaluated `(async () => { ... requestAnimationFrame ... })()` can come back
  as `{}` with no exception. Install the counter synchronously, sleep in the harness, then
  read it:

```js
// evaluate, then time.sleep(3), then read in a second evaluate
window.__f = 0; window.__t0 = performance.now();
(function loop(){ window.__f++; requestAnimationFrame(loop); })();
// read: window.__f / ((performance.now()-window.__t0)/1000)
```

- **`--virtual-time-budget` fast-forwards timers, so it SKIPS an animation instead of
  sampling it.** A `--screenshot --virtual-time-budget=N` run advances the clock to N and
  paints once, so every frame of a timed sequence is already finished or already torn down.
  Sampling such frames reports "the animation never rendered" — a wordmark measured 0 bright
  pixels at 400/1000/1900/2600ms while the live page was showing it perfectly. Capture from
  the **attached CDP session at real wall-clock times** instead: navigate, then loop
  `while (time.time() - t0) * 1000 < target_ms: time.sleep(0.02)`, and
  `Page.captureScreenshot` at each target. That produced the true sequence (rings at 900ms,
  text legible at 2100ms, overlay gone by 3300ms). Use virtual time only for settled-state
  screenshots, never for anything time-dependent.
- **`background-clip: text` does not composite under a 3D transform in Chrome.** Gradient
  text painted nothing at all while letters animated through `rotateX`, so the element existed
  with correct colour, opacity, size and position and rendered zero pixels — a probe that only
  reads computed style calls it fine, and a pixel count calls it missing. Read it as a
  compositing interaction, not a CSS typo: when a text effect uses `background-clip: text` (or
  `-webkit-` variant) and the same element carries a 3D transform or `perspective` ancestor,
  replace the clip with a solid `color` plus `text-shadow` glow, or drop the 3D transform.
  Verify by pixel count, not by computed colour.
- **Do not reuse hit coordinates from a still-settling 3D camera.** On a GPU-paced software render loop, a wall-clock delay can elapse while the camera has advanced only a few frames. If labels are visible but CDP clicks miss, measure viewport geometry and establish a stable rendered pose first. Project the actual world-space control face through the candidate camera (including its lens and canvas bounds) or reacquire from a stable screenshot. Confirm the click by its real action/receipt, not the screenshot or pointer event alone.

- **A frozen animation still passes an fps probe.** A `requestAnimationFrame` counter
  measures the compositor's cadence, not whether your renderer ran. A close-then-reopen
  path that failed to restart the render loop measured a healthy **79 fps over a still
  image**. Prove motion independently — capture two screenshots a second apart and compare
  their hashes — and after any open/close or resize cycle, assert the loop was actually
  restarted, not merely that the element is visible again.
- **Attribute frame cost by toggling layers, not by reading the code.** With several
  stacked renderers, hide one layer's canvas (`style.display = 'none'`) and re-measure,
  then swap. Three passes — all layers, A only, B only — turn "it feels laggy" into
  `both 22 fps · dust alone 45 · nodes alone 100`, which names the culprit and sizes the
  fix. Quote the per-layer numbers; a single end-to-end figure cannot tell you which layer
  to optimise.
- **`gl.readPixels` after a frame is composited returns zeros.** A probe that counted lit
  WebGL pixels this way reported `0` on a canvas that was demonstrably drawing, because
  the drawing buffer had already been presented. To prove a WebGL layer painted, use
  `Page.captureScreenshot` and measure the returned image (non-black pixel fraction), or
  read pixels inside the same frame you drew. Do not report "nothing rendered" from
  `readPixels` alone.
- **A `--screenshot` CLI run cannot be signed in, so it silently tests the wrong state.**
  `chrome --headless --screenshot --virtual-time-budget=N` has no way to pass a cookie or a
  bearer, and a navigation cannot carry an `Authorization` header. Against an auth-gated app
  it therefore renders the signed-out page — or the login redirect — every single time, and
  the run "succeeds". This matters most when you are trying to *prove a signed-in view is
  fixed*: the CLI capture cannot distinguish working from broken, and a signed-out render
  looks like a plausible pass. If the page's behaviour depends on a session, the only honest
  capture is a CDP client that seeds the cookie before the first navigate. Treat "I took a
  screenshot" as evidence about the signed-out state only, and say which state each image
  shows.
- **A gated page redirects, and navigation cannot carry a bearer.** When `GET /` returns
  `302 → /login` without a session cookie, the browser loads the login page — so every probe
  returns `null`/`false`/`0` and reads as "nothing loaded at all". Seed the cookie with
  `Network.setCookie` **before** the first `Page.navigate`, because a navigation cannot send an
  `Authorization` header; then plant the bearer in `localStorage` for the app's own fetches and
  navigate once more. Pass the bare cookie value to `Network.setCookie`: a `name=value` string in
  the value field is stored literally, the cookie is then invalid, and the gate redirects to login
  again. Confirm the boot by asserting a shell element (a composer, a nav rail) exists, not merely
  that the document has a body.
- **A value setter belongs to the element's own prototype and fails silently otherwise.**
  `Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set` called on an
  `<input>` leaves the field empty with no exception, so the app correctly treats the form as
  blank and returns early — which reads as "the send button does nothing". Read `el.tagName` and
  pick the matching prototype (`HTMLInputElement` vs `HTMLTextAreaElement`), then assert the
  value actually landed (`el.value === expected`) before clicking.
- **The control behind one id can change role mid-flow.** A composer's send button that becomes
  a stop button during a running turn means clicking `#ms-send` while busy *cancels the turn*
  rather than sending — and the absent refusal then looks like a UI bug. Enumerate the controls
  in that slot first (`Array.from(document.querySelectorAll('#send, .stop'))`) and quote what you
  found; drive the intended path (a keyboard event on the composer) rather than assuming the id
  still means what it meant when idle.
- **Read the store the app actually uses — `localStorage` and `sessionStorage` are different.**
  Probing `localStorage.getItem('x')` on an app that persists to `sessionStorage` returns `null`
  and reads as "state is not persisted" when it is. Grep the source for the storage API and the
  exact key before asserting absent persistence; report the key and the mechanism you found.
- **A selector you invented is not a selector the app uses.** Probing with a guessed class (`.session-row`, `.pane-open`) returns 0 and reads as "the feature is broken" when the app nests rows one level deeper than assumed. Never report a zero count as a defect until you have read the actual markup: query the container the module writes into (`#session-list`), then report `children.length`, and only then look for a row class. The sequence that avoids the false alarm is: read the render function in source → find the container id it appends to → count that container's children. A guessed selector costs the owner's trust and a corrected retraction.
- **A non-identity `transform` on a centred element is centring, not displacement.** Reading `getComputedStyle(el).transform` on a fixed element styled `left: 50%; transform: translateX(-50%)` returns `matrix(1, 0, 0, 1, -457.688, 0)` — a large negative X that looks exactly like the dock being shoved off-screen, while the element is correctly centred because its width is ~915px. Compare the translate to **half the element's own width** before concluding anything is off-screen, or use `getBoundingClientRect()` which already accounts for transforms. Reporting a transform value as a positional defect is a probe error dressed as a layout bug.
- **A hit-test that lands on a child proves nothing about occlusion.** `document.elementFromPoint(cx, cy)` at a button's centre returning a `SPAN` is usually the button's own label, not an overlay covering it. Walk `parentElement` from the hit until you find a node that is *not* a descendant of the element under test; only a foreign ancestor means something is genuinely on top. Without that walk, every butto with an icon reads as "covered".
- **Count the destination, not the attribute, when a control and its target share an identifier.** A probe collecting `[data-pane]` returned 14 for a shell with 7 panes: the dock **buttons** carry `data-pane` as an open-target plus the seven `<section>` panes carry it as identity, so the element count doubled and read as duplicated panes. Select the element type that owns the semantic (`section[data-pane]`) and reconcile any surprising count against the markup before reporting it as a defect — an inflated count from a shared attribute is a probe bug, and it costs the owner's trust in every other number in the same report.
- **Verify "floats over, not replaces" by visible-area arithmetic, not by the class name.** A HUD/overlay contract means the substrate stays visible behind the panel. After opening one, compute the pane rect and the substrate rect and report the **fraction of the substrate still uncovered**: `orb 1,296,000 px², pane 149,308 px², 88% visible`. `classList.contains('open')` proves an intent, not a layout, and says nothing about whether the pane covers the thing it is supposed to overlay.
- **Drive keyboard contracts with real key events, and quote the shortcut set you tested.** One-key-press affordances (`g`, `m`, `a`, `Esc`) are part of a one-handed contract and are only proven by `Input.dispatchKeyEvent` with `type: keyDown` **and** `keyUp`. Report the shortcut → pane mapping that actually opened. A probe that crashes on the second key teaches nothing about the first: pass `code: 'KeyG'` and the numeric `windowsVirtualKeyCode` rather than deriving them from the character string, since `'g'.toUpperCase().charCodeAt` on a value that is already a plain character silently produces the wrong key or throws.
- **`el.focus()` does not set `:focus-visible`.** A computed `outline` read after a
  programmatic focus returns `none` on a page whose CSS is entirely correct, producing a
  false accessibility defect. Send real key events instead —
  `Input.dispatchKeyEvent` with `type: keyDown` **and** `keyUp`, `key: 'Tab'`,
  `windowsVirtualKeyCode: 9`, `nativeVirtualKeyCode: 9` — then read the outline on
  `document.activeElement` after each press. Retract a focus finding plainly when the
  real-key check passes.
- **Do not drive a tab/pane shell through `location.hash` unless the app registers a hashchange listener.** A shell that swaps panes on click events alone silently keeps the default pane, so every "tab" audits as the same screen — an entire sweep then measures one page N times and reports false no-ops. Click the real control (`document.querySelector('[data-tab="x"]').click()`) and assert the expected pane is active before probing it.
- **A probe injected after page load is wiped by the next navigation.** Any `window.*`
  state you install (fetch log, error handlers) must be evaluated *before* `Page.navigate`,
  or it is gone by the time the app runs. Symptom: the log comes back empty and you
  conclude the app made no requests.
- **A rendered page is not a hydrated page.** A framework/SPA console can present full
  markup with zero API calls and empty data slots. Assert the fetch log and the populated
  fields, not the DOM's existence.
- **`--dump-dom` runs no JavaScript.** It is useless for SPA state, canvas content, or
  computed styles; use `Runtime.evaluate`.
- **A blank canvas region can mean unpainted or sampling outside the drawn area.** A probe
  that reads only the top-left corner of a large canvas reports `painted: 0` while the
  force-graph renders in the middle. Sample **the whole canvas**, walking on a stride for
  speed, and report the painted bounding box so a real graph is distinguishable from an
  empty one:

```js
const cv = document.querySelector('canvas'), c = cv.getContext('2d');
const d = c.getImageData(0, 0, cv.width, cv.height).data;
let painted = 0, box = [1e9, 1e9, -1, -1];
for (let y = 0; y < cv.height; y += 2)
  for (let x = 0; x < cv.width; x += 2) {
    if (d[(y * cv.width + x) * 4 + 3] > 12) {
      painted++;
      box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)];
    }
  }
JSON.stringify({ painted, box });
```

- **A `2D` canvas has no `z`; calling a flat force-graph "3D" is a critique, not a
  measurement.** Read `getContext('2d')` vs `webgl`, perspective/rotate transforms, and the
  depth attributes before agreeing or disagreeing with an owner's description of what they
  see — quote the rendering mode in the report so the vocabulary stays anchored.
- **Create the target on `about:blank`, configure it, then navigate.** `PUT /json/new?<url>`
  begins loading as soon as the target exists, so `Security.setIgnoreCertificateErrors`,
  cookie seeding and device metrics all arrive *after* navigation started. Against an HTTPS
  host with a self-signed or wrong-SAN certificate, every capture is then Chrome's
  `ERR_CERT_AUTHORITY_INVALID` interstitial rather than the app — and an error page OCRs and
  sizes plausibly enough to be mistaken for a thin UI. The sequence that works: new tab on
  `about:blank` → `Security.setIgnoreCertificateErrors` → `Network.setCookie` →
  `Emulation.setDeviceMetricsOverride` → `Page.navigate`. Then **prove the image is the page**
  before judging it: assert `document.title` or a substring of `document.body.innerText` that
  only the real app contains. A whole review built on interstitial screenshots produces
  confident findings about a page no one looked at.
- **Take one fresh tab per capture.** `Page.captureScreenshot` never returns once a
  long-lived EventSource/SSE connection is attached under `--headless=new`, and a
  `location.reload()` while that stream is open wedges it the same way. Open a new tab for
  each capture; navigating by hash *within* a tab is fine, reloading a streaming tab is not.
- **Never `awaitPromise` a click whose promise cannot settle.** Evaluating
  `document.querySelector('#ok').click()` with `awaitPromise: true` hangs whenever the click
  opens a `confirm()`/modal whose own promise resolves only after further input — the dialog
  is waiting on you while you are waiting on it. Evaluate the opening click un-awaited, then
  drive the dialog's buttons in separate evaluates and read state between them.
- **A rendered value can be a stale cached asset, not a source bug.** Two conflicting `Cache-Control`
  headers on one script (for example `max-age=600` and `no-cache`) make the CDN serve the old bundle
  while the source and the origin are correct, so the page shows old sample values. Before judging a
  value that disagrees with the source, run the probe with `Network.setCacheDisabled({cacheDisabled:
  true})` and compare the rendered value to the served file's hash. A value that appears only with the
  cache enabled is a delivery defect, not a rendering one.
- **Device metrics must precede navigation** to be reflected in the first render; setting
  them afterwards leaves the layout at the default viewport.
- **A screenshot of a deployed app is only as current as its build.** Capture the served build identity (hash, commit, or release id) with each set of screenshots. A review of captures taken before the last deploy describes a page that no longer exists, and its findings must be re-captured, not patched.
- **Fixed `--window-size` alone does not prove a mobile layout.** Prefer
  `Emulation.setDeviceMetricsOverride` with `deviceScaleFactor: 1` and take the screenshot
  from that same session.
- **Navigation works but the top bar is empty.** Assert that specific header fields are
  populated, not just that a screen swapped: a screen can render while `data —` and
  `uptime —` stay unfilled. Report the populated values, not the element's existence.
- **Script access-control failures look like a broken page.** `chromium`-driven CDP needs
  `--remote-allow-origins=*` when connecting to the debugger socket, or the WebSocket
  upgrade is refused with no useful browser-side error.
- **A hand-rolled CDP client must complete the WebSocket HTTP upgrade and answer ping
  frames.** Skipping the `GET … Upgrade: websocket … Sec-WebSocket-Key` handshake hangs the
  client forever on the first read; leaving opcode-9 PINGs unanswered drops the session
  mid-probe. If you are not using `scripts/cdp.py`: assert `101` on the upgrade, then handle
  opcode 9 by echoing a PONG (0x8A) with the same payload before reading the next frame.
- **Firefox 136+ has no CDP transport at all.** It must be driven over WebDriver BiDi
  (different wire protocol, different endpoints) — see
  `references/browser-protocol-quirks.md` before attempting a Firefox probe.

## Verification checklist

```text
[ ] client connects and receives a real Runtime.evaluate result
[ ] device metrics set before navigation, not after
[ ] probe state installed before navigation when auditing fetches/errors
[ ] focus measured with real Tab key events, not .focus()
[ ] overflow judged per-element with ancestor overflow classification
[ ] empty space measured (unused viewport bottom, panel fill %) — not just overflow
[ ] one independent visual read of the screenshots before calling the layout finished
[ ] harness eval helper tolerates non-JSON returns (number/bool), not just strings
[ ] screenshot bytes read from the unwrapped result (`['data']`, not `['result']['data']`)
[ ] canvas sampled across its whole area, with a painted bounding box reported
[ ] frame throughput measured over forced composites, not an idle rAF delta
[ ] load average read before treating a capture timeout as a product defect
[ ] console/log entries filtered to the candidate origin before being reported
[ ] WebGL renderer string read and quoted beside any frame-rate figure
[ ] motion proven by two differing screenshots, not by an fps counter alone
[ ] per-layer cost measured by toggling each renderer, not inferred from code
[ ] WebGL paint proven by screenshot analysis, never by readPixels after composite
[ ] specific header/metric fields read as populated values, not just present
[ ] element counts reconciled against the markup before being reported as defects
[ ] selectors taken from the app's own render function, never guessed
[ ] any transform read compared against half the element's width before calling it displaced
[ ] an app/screenshot that fails to boot was checked for GPU/launch flags before being called broken
[ ] a 3D or symmetric subject captured from a non-degenerate angle before "nothing rendered" was reported
[ ] hit-test walks parents to a non-descendant before claiming occlusion
[ ] overlay verified by uncovered-substrate area, not by a class name
[ ] keyboard contracts driven with real keyDown+keyUp events, mapping quoted
[ ] target tab opened on about:blank, configured, then navigated
[ ] first screenshot proven to be the app (title/innerText), not a cert interstitial
[ ] session cookie seeded before the first navigate; boot confirmed by a shell element
[ ] form values set through the element's own prototype and read back as landed
[ ] the control at a probed id enumerated before use — it may change role mid-flow
[ ] storage read from the API the source actually uses (localStorage vs sessionStorage)
[ ] a cluster of total-failure probes treated as a harness bug, not a product defect
[ ] one fresh tab per capture; never reloaded a tab holding an open stream
[ ] no awaitPromise on a click that opens a modal
[ ] scroll probe proves the page can scroll when content exceeds the viewport
[ ] every sub-resource checked for a browser-applied content type, not just HTTP 200
[ ] hidden controls asserted to compute display:none, not trusted from the attribute
[ ] reused fixed-position chrome class has its offsets cleared in flow context
[ ] screenshots taken from the same CDP session and viewport
[ ] contrast measured from same-session rects with a percentile spread, not a guessed region
[ ] contrast harness validated on a known-white-on-black element before any LOW is acted on
[ ] screenshot capture time and served commit/build recorded beside the images, and checked against the latest deploy before review
[ ] vision-model verdicts on a chart or dense region confirmed numerically (non-background pixel fraction in a crop) before they are reported
[ ] long tables reviewed from viewport-height captures, and data-level claims (duplicates, counts) checked against the store, not the screenshot
[ ] pane/tab navigation driven by clicking the real control, with the target pane asserted active before probing
[ ] any test account or session created for the probe is recorded and deleted, with a before/after count read back
```

## Vehicle and occupant pixel gates

For a drivable-vehicle candidate, capture at least one stationary entered frame and one moving frame from the same fresh CDP session. Gate the actual owner requirement from pixels: the occupant must be discernible behind the glazing and no head/body may protrude through the roof or body; a DOM state such as `driving=true` is not visual evidence. If the first review finds clipping or an obscured occupant, repair the candidate, recapture both states, and rerun the full deterministic gates before accepting the successor.

When the owner names a specific vision route, invoke that route directly with the prompt on stdin and the fresh image paths; do not substitute a different provider/model and call the verdict equivalent. If a visual provider returns a transient failure, retry once with a compact packet before recording pixel review as unavailable; preserve the failure and never convert a functional smoke into visual acceptance.

## Vehicle and occupant pixel gates

For a drivable-vehicle candidate, capture at least one stationary entered frame and one moving frame from the same fresh CDP session. Gate the actual owner requirement from pixels: the occupant must be discernible behind the glazing and no head/body may protrude through the roof or body; a DOM state such as `driving=true` is not visual evidence. If the first review finds clipping or an obscured occupant, repair the candidate, recapture both states, and rerun the full deterministic gates before accepting the successor.

When the owner names a specific vision route, invoke that route directly with the prompt on stdin and the fresh image paths; do not substitute a different provider/model and call the verdict equivalent. If a visual provider returns a transient failure, retry once with a compact packet before recording pixel review as unavailable; preserve the failure and never convert a functional smoke into visual acceptance.

For procedural vehicle cabins, avoid an opaque cabin block when the acceptance property is occupant visibility: use explicit pillars/beltlines around transparent glazing, place the seat below the roof line, and inspect both near-side and front/rear views when available. Treat reduced glass opacity or disabled depth testing as a rendering aid only; re-check that the vehicle still reads as a vehicle and that the occupant is not hidden or exposed.

## Reading a rendered 3D scene without eyes

When there is no vision tool and the deliverable is a 3D scene, luminance sampling of the
captured PNG answers the questions that matter: did it render, and is any region
unreadably dark or blown out. Downsample to an ASCII luminance grid for composition, then
quantify:

```python
# per sampled pixel: L = R*0.3 + G*0.6 + B*0.1
# bright: L > 180   mid: 60 <= L <= 180   dark: L < 60
# blown: R > 250 and G > 250 and B > 250   (only meaningful WITH the others)
```

Calibrate against a region you know is correct before believing the numbers: a kitchen
interior reading `bright 58% / blown 6.2%` was genuinely overlit by five point lights, while
the same metric flagged the outdoors as fine at `dark 94%`. Both readings were real — the
lesson is that a single percentage is not a verdict; compare zones against each other and
against a known-good one.

**A flat roof slab at camera height hides an entire interior.** An orbit camera at y≈6.4
over walls 5.6 tall renders a solid roof as the whole frame, and the ASCII grid shows a
uniform mid-tone with no interior detail. If a top-down/orbit view must see inside, omit the
roof and keep only a parapet, then light the room explicitly — an open roof leaves interiors
in shadow. Conversely, do not silently delete a roof the owner asked for: it is a camera
design decision, so state the trade.

## Reviewing captures with a vision model

**Bind every capture to the build that produced it, and re-capture after any deploy.** A
screenshot set taken before a deploy describes a page that no longer exists, so every
finding in it is stale in one direction or the other — arguing about a defect that is
already fixed, or missing the regression the deploy introduced. Record the served commit,
release stamp, or asset hash beside the images, compare it to the latest deploy, and when
they disagree, re-capture rather than patching the findings. The cost of skipping this is a
review cycle spent on a deleted page.

- A vision pass is a candidate reviewer, not a measurement. Two passes over the same full-page shot can disagree on whether a chart is blank or plotted; resolve the disagreement with a DOM probe and a crop of the region, then report the measured result. A `null`/blank plot in a viewport shot is the most common false blocker: a chart whose mount begins slightly below the fold captures as an empty white band. Probe for the real drawing elements before accepting "the chart is blank":

```js
const mount = document.getElementById('telemetryMount');
const svg = document.querySelector('#telemetryMount svg');
JSON.stringify({
  mount: mount && mount.getBoundingClientRect().toJSON(),   // note y + height
  paths: document.querySelectorAll('#telemetryMount svg path').length,
  bigSvgs: [...document.querySelectorAll('svg')]
    .map(s => ({w: Math.round(s.getBoundingClientRect().width),
                h: Math.round(s.getBoundingClientRect().height),
                paths: s.querySelectorAll('path').length,
                y: Math.round(s.getBoundingClientRect().y + scrollY)}))
    .filter(s => s.paths > 3).sort((a, b) => b.paths - a.paths),
});
```

  A dozen paths and a ~1000×450 SVG means the chart is drawn; the screenshot simply cropped it. Then capture the chart on its own terms — scroll it into view for a context shot, and take a clipped `Page.captureScreenshot` at the SVG's own rect (`captureBeyondViewport: true`) for the detail shot the reviewer can actually read. Do not report a rendering failure you have not disproved this way: it is a blocker claim, and the cheapest possible check refutes it.
- **A small SVG is usually an icon, not the chart.** Search for all `<svg>` elements and rank by `path` count and area before assuming you found the visualization.
- A full-page (`captureBeyondViewport: true`) capture is the right artifact for composition questions, but dense SVG charts downscale badly in it. Pair it with a per-region clipped capture.
- Run the vision pass per viewport (desktop, wide, tablet, mobile) on a fresh capture, and crop dense charts to their own region before asking.
- Check the date and build in the capture against the clock and the deployed build before flagging anything as stale or future-dated. A reviewer that reads the current year as wrong has seen the wrong thing or has no clock to compare against.
- Accept only findings that cite a location and a measurement or quoted text. Drop findings that name placeholder or test data without a source for the claim.
- **A full-page capture of a very long table is a hallucination prompt.** A viewport-height (≈900px) capture per pane is the reviewable artifact; an 18,000px full-page shot of a 200-row table downscales rows into texture and the model invents duplicates that one SQL query (`COUNT(*)` vs `COUNT(DISTINCT ...)`) disproves. Answer any data-level claim — duplicates, counts, wrong values — by querying the store the page renders from, not by re-reading the pixels.
- **A “clipped text” finding needs a crop before it is believed.** Vision passes report fragments like a two-word stub at a panel edge as a real overflow defect; read the element's `scrollWidth`/`clientWidth` and its computed `overflow`, and quote the full text if the string is genuinely truncated in the DOM. A fragment produced by an annotation whose full label lives elsewhere is a layout question, not a content bug.
- **Consistency findings across one view are the highest-value output of a review pass.** The same server rendered under three different names on one screen is real and cheap to fix; a vision model may report it, but confirm each name by reading the rendered text rather than trusting the paraphrase.

## Test accounts and seeded sessions

- Any login or account created to reach a gated page is test state on the target system. Record its id and name at creation, remove its sessions and row afterward, and read back the count of remaining test rows. Creating one without a cleanup read-back leaves test users in production.
- **A cookie outlives the account that issued it.** Deleting the test account and then reusing its saved cookie yields a redirected session with `document.body.innerText` still readable — the probe returns `auth.css` as the only stylesheet, empty rects for every app selector (`null` from `getComputedStyle`), and reads as "the app renders nothing". Before blaming the page, assert the shell exists (`document.querySelector` a nav rail or composer) and check that `document.styleSheets` includes the app's own sheets. A single login-page stylesheet means the session is dead, and the fix is a fresh account, not a UI investigation.
- **Promoting a throwaway account to reach an admin pane is an effect on the target.** Grant the minimum role, do the capture, then delete the sessions and the row and read back that the account count returned to its pre-capture value. Report both counts; "I cleaned it up" without the numbers is not auditable.

## References

- `scripts/cdp.py` — dependency-free CDP client (`open_page`, `WS.call`/`eval`/`js`/`shot`/`tab`).
  Resolves the browser itself, uses a fresh temp profile, answers PING frames, and unwraps
  `result` for you.
- `scripts/measure-contrast.py` — one-shot contrast audit: live element rects, same-session
  `Page.captureScreenshot`, percentile luminance spread, `PASS`/`LOW` per element, and a
  consolidated failure list. Use it instead of hand-rolling the measurement again.
- `references/browser-protocol-quirks.md` — Chrome 156+ CDP launch/pipe quirks (joined `--user-data-dir`, NUL-delimited frames), Firefox 136+ WebDriver BiDi essentials (no CDP, no document-level network events), and browser-kill discipline.
