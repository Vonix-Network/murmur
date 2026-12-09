---
name: zeon-console-surface-authoring
description: Build first-party Zeon console UI surfaces.
license: MIT
author: Oro
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/zeon-console-surface-authoring sha256:cbdc0fcf0573a6ef; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Authoring a Zeon console surface

## When to Use

Use when building a web UI surface inside the Zeon console — an IDE, editor, dashboard
pane, or any panel that mounts into `section[data-ms-view]`. Also use when a hand-built
surface renders wrongly and the cause is not obvious, or when adding a surface that must
be served under the console's own CSP.

A surface is one vanilla JS module + one CSS file, served by `include_str!` under
`script-src 'self'`. No bundler, no CDN, no framework, no editor library. Every rule
below earned its place by catching a real defect.

## Why hand-built beats vendoring here

The console already ships without a bundler or a CDN, so it has no third-party asset
licence to carry. Vendoring Monaco/CodeMirror/Ace would add 1–3 MB, a build step and a
licence row — to get a textarea with colours. A first-party IDE is ~900 lines of JS plus
~320 of CSS and is testable without a DOM harness.

## Layout rules that survived measurement

1. **Regions that must stay on screen together belong in one CSS grid with named
   areas**, never nested flex chains. The IDE is
   `grid-template-areas: "activity side main" / "activity side term" / "note note note"`.
2. **Measure, never infer.** Open the built surface in headless Chrome over CDP and read
   `getBoundingClientRect()` for every region. A first build looked right and measured
   `editor 1018×689 / terminal 1018×96 / side 232×837`; those numbers are the proof, not
   the screenshot.
3. **Narrow screens collapse the side panel to an overlay**, not a narrower column: a
   232px panel on a 700px window leaves the code unreadable.
4. **A transparent textarea over a painted layer** is the right editor primitive:
   `color: transparent; caret-color: visible` keeps caret, selection, IME and undo
   native while a highlighted div layer supplies colour. Do not reimplement a caret.
5. **Line numbers and code share one scroll container.** Two independently scrolled
   elements drift out of alignment, always.
6. **A region whose content the operator types into does not share a band with the
   controls.** A control bar laid across the bottom puts itself in the same visual band as
   the composer, and both read as one toolbar — the composer stops looking like a place to
type. Give controls their own edge (a vertical rail on one side) so the layout reads as
three regions that do not overlap: controls, the instrument, the transcript.
7. **When a panel is floated, match the composer to its width.** A floated 420px transcript
   above a 640px composer reads as two ragged columns; measure both with
   `getBoundingClientRect()` and make the widths equal so they read as one docked unit.
8. **Derive a visualization's geometry from the data, not from array index.** A spiral placed by
   `i % ARMS` looks like a galaxy and encodes nothing. Radius from depth, arm from the sector,
   angle from sibling order — and gate the relations, not "does it draw". Full recipe, the
   sector-vs-root trap and the mutation-proved gate are in
   `references/data-derived-layout.md`.

## A capability spanning tool description, schema, validator and client has FOUR contract layers

A capability can be built, unit-tested on both sides, and still be unreachable — the layers that
must agree live in different languages and nothing type-checks across them:

```
tool DESCRIPTION    what the model reads and therefore what it sends
tool schema enum    render_kind: ["chart", …, "nav"]
server validator    the enum variant + the parser mapping the wire string to it
client trigger      panel_id.startsWith('nav-')
```

Measured: the client triggered on a `nav.` prefix while the server validated `panel_id` against
`[A-Za-z0-9_-]` and refused a dot; no render kind existed to carry the request; and the
tool-schema enum did not list one. The model therefore had to claim its spec was a `table`, was
refused as a shape mismatch, and told the operator it had no such tool. Every gate was green
throughout — the client suite called the handler directly and the server suite tested its own
validator, and neither crossed the wire.

**The description is the layer that makes the other three reachable, and the one that goes
stale.** It was broken twice on the same feature, in opposite directions: it named an enum value
that did not exist (so the model sent a shape the new code correctly refused — the code was right
and the product was broken, because the model obeys the description); then it claimed the request
had taken effect, so the model relayed "the panel is open" for a pane that never opened.

**Expect the layers to fail one at a time, and do not declare victory after each.** This feature
failed in five successive layers, each hidden behind the previous fix: the client prefix used a
character the server forbade → no render kind existed on the wire → the tool-schema enum omitted
it → the live stream called a block-local handler and bypassed the decorator → the operator's own
word (`setup`) resolved to no pane, so the model invented `approvals`. Each fix was correct and
each shipped a working-looking product that still did nothing. **The only test that ends this
chain is driving the operator's literal sentence through the real surface and reading the
resulting DOM** — every intermediate unit gate passed throughout. When one layer is fixed, assume
the next is broken and re-run the end-to-end path rather than a narrower probe.

**A refusal must name the resolution, not just the failure.** Listing mounted pane ids left the
model to guess which one the operator meant, and it guessed wrong — a real pane opened, not the
requested one, and the transcript read as success. Resolve synonyms and one-edit near misses
against the live catalogue, refuse only genuine ambiguity, and have the confirmation name BOTH
words (`pane "settings" (you asked for "setup") is open`). A silent redirect is the same defect
one layer down.

The full rule list — enumerate all four layers, character classes as security boundaries,
refusal design, operator-word resolution, redirects naming both words — is in
`references/wire-capability-contracts.md`. Read it before adding any capability the model can
invoke against the UI.

## A message is never a scroll container

**The transcript scrolls; a message inside it does not.** An inner scrollbar makes a long
answer unreadable in one pass and steals the wheel from the conversation, which is the only
thing the operator expects to move.

Measured failure: `.approval-body` carried `max-height: 120px; overflow-y: auto`, so a long
approval could only be read a slice at a time while the surrounding transcript sat still.
Two scroll regions competed and the inner one always won.

State it as ONE rule over the whole message surface, not per element — and put that rule
**last in the stylesheet**, because a mid-file rule loses to any later selector of equal or
higher specificity. A one-class selector also loses to a two-class one, which is exactly how a
scroll defect survives a *second* owner report after being called fixed:

```css
/* last rule in the file */
:is(.ms-msg, .ms-msg-body, .ms-block, .ms-thinking, .ms-thinking-body, .b) {
  overflow-y: visible !important;
  overflow-wrap: anywhere;
}
```

Measured: `.ms-msg.context .ms-msg-body { max-height: 22em; overflow: auto }` held a
17k-character system prompt in a ~240px inner scroller through a full "green" audit, because
the blanket rule sat near the top of the file and used a single class. `:is()` takes the
highest specificity of its arguments, and `!important` on `overflow-y` alone is what makes the
rule survive a future three-class selector.

**Do NOT put `max-height: none !important` in that blanket rule.** A legitimate disclosure
clamp must still work: a folded tool block is `max-height: 4.5em; overflow: hidden`, shows no
scrollbar, and expands on one click. Killing every `max-height` un-folds every collapsed block
in the transcript — a real regression traded for a phantom one.

The distinction that decides each fix:

- **Truncation is a visible fold** — `overflow: hidden` plus a fade and a chevron on the label.
  No scrollbar can appear and reaching the rest costs one click. Keep it.
- **Scrolling is a hidden trap** — `overflow-y: auto` with any `max-height`. The operator has no
  affordance and the inner box wins every wheel event. Remove it, always.

`overflow-wrap: anywhere` covers the other direction: a wide line must wrap, not scroll
sideways.

**One documented exception, and it is horizontal only:** `.md-table-wrap { overflow-x: auto }`.
A wide table scrolls inside its own box so the *transcript* never scrolls sideways. Horizontal,
bounded, and not a message cap — say so in the comment or the next editor removes it as
inconsistent with the rule above.

**Fix the class, not the instances.** An audit of one surface finds the message scrollers that
exist today; the rule above is what stops the next element adding one. The same distinction runs
through this whole skill: a per-element fix is a patch, a rule over the surface is the repair.
When you find yourself writing the third `max-height: none` for a third element, stop and write
the selector list that covers the family instead.

Prove it by enumerating, not by reading the rule:

```js
const scrollers = [];
Array.from(document.querySelectorAll('.ms-msg, .ms-msg *, #msgs .b, #msgs .b *')).forEach(function (e) {
  var s = getComputedStyle(e);
  if ((s.overflowY === 'auto' || s.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 1)
    scrollers.push((e.className || e.tagName) + ' ' + e.scrollHeight + '>' + e.clientHeight);
});
// expect []
```

The empty array only proves the *current* transcript has no tall message in it, so say that
when reporting: the rule makes an inner scroll impossible, but the probe did not exercise a
500-line approval.

## A module that owns an element's CONTENTS does not own its IDENTITY

`host.className = 'ur-root'` looks like initialisation and is a deletion: it removes the
`class` the markup gave the element, so a selector like `.ms-perf .ur-host` stops matching
and `position: absolute` never applies. The panel then renders static, at auto width, in
whatever container it happens to sit in.

Always `host.classList.add('ur-root')`. When a surface renders wrongly and the CSS looks
correct, check `element.matches('<selector>')` in the live DOM FIRST — a selector that does
not match explains a wrong render faster than reading the stylesheet three times.

## Popups: three things must all be true

A floating panel anchored to a control needs all three, and each failure looks identical
from the outside (static box, wrong size, wrong place):

1. **The host must be a `<span>`, not a `<div>`, if its container is a `<p>`.** A paragraph
   cannot contain a div; the parser HOISTS it out of its anchor, and it loses the positioned
   ancestor. Use a span with `display: block`.
2. **The anchor needs `position: relative` AND `align-self: flex-start`** when it sits in a
   flex row. Flex defaults to `align-items: stretch`, so the anchor fills the row height and
   a child anchored to `bottom: 100%` floats hundreds of pixels above the control.
3. **The mounted module must not overwrite the host's class**, per the rule above.

Measure the anchor and the popup separately: `wrap: [43,20]` beside `host: [340,276]` is
correct; `host: [133,605]` means the popup is being stretched by the row.

## State that belongs to the deployment belongs in SETTINGS, not in the request

A per-request field that repeats a value the server already has makes that value a
property of the browser tab: a second profile gets a different answer on the same session,
and a cron turn gets none at all. Put it in the settings schema, read it on the server per
turn, and keep the request field only as an explicit per-turn override.

Watch for the enum-mismatch trap when doing this: the UI's word for an action is not the
wire's word. A resolve route accepting `once`/`deny` while every caller sends `approve`
fails on every call — and the server refusing an unknown choice (correct, fail-closed) is
what made it a silent no-op rather than an error anyone saw. Translate the word in the one
layer that talks to the route, and assert the WIRE word in the gate, not the button's word.

## Popups cost reading space; a permanent panel is a design decision

A gauge or status panel that owns a strip of the conversation trades reading space for a
number looked at occasionally. Prefer a control in the composer row with a hover/focus
popup: closed by default, opened on `mouseenter`/`focus`, closed on `mouseleave`/Escape,
and the button also toggles so a touch device has a way in. Assert all five states.

## Response-shape discipline (highest-yield rule)

**Read the live API before writing a client.** Guessing fails silently rather than
loudly. Measured from one session:

| guessed | actual | symptom |
|---|---|---|
| `entry.is_dir` | `kind: "dir" \| "file"` | every directory opened as an empty document |
| `view.content` | `view.text` | editor showed an empty file that had content |
| `{tool, arguments}` | flat `{path, content, overwrite, base_digest}` | save refused by the deserialiser, did nothing |
| `tab.dirty` (property) | `editor.dirty(tab)` (method) | status said "saved" for edited work; save returned on its first line forever |

That last one is the archetype: **a phantom property read yields `undefined`, so
`!tab.dirty` is `true` and the guard fails open into silence.** Two separate readers of
the same non-existent field existed. When a state check returns a boolean, assert it in
a gate.

## Saving is the approval flow

Never add a direct-write route for an editor. Post the new text with the `base_digest`
the read returned to `/api/approvals/request`; the server refuses a stale digest. Render
that refusal as given — the operator's file changed underneath them.

**A queued write is not a save.** Report `queued for approval`, never `saved`: the file
has not changed yet, and that difference is the whole point of the gate.

## Security posture (non-negotiable)

- `textContent` / `createTextNode` only. No `innerHTML`, no `eval`, no `new Function`, no
  inline handlers — the CSP enforces it and a gate greps for it.
- Highlighting returns `{text, cls}` spans the caller turns into text nodes, so a file
  containing `<script>` renders those characters.
- Markdown is parsed into DOM nodes, never converted to an HTML string.
- Scan comments and strings BEFORE keywords, or a keyword inside a string becomes a
  keyword and the highlighter stops being trustworthy.

## Refusals must appear where the click happened

A binary file answers `workspace_not_text`. Putting that in a status strip reads as
"nothing happened" when the click was on a tree row. Render the refusal **in the
surface's own space**, name the reason, offer the useful next step ("this editor shows
text; use the terminal"), and open no empty tab.

**Separate "your content is invalid" from "this surface cannot do that".** Falling through a
valid request into a generic error path attributes the failure to the caller's data. A
navigation event delivered to a page with no navigation module rendered
`unreadable panel — panel content refused: unknown render kind`, which tells the operator the
agent sent garbage; the spec had passed server validation and the page simply had nowhere to
route it. Branch on the capability and say so — the verb, the target, and which surface can
carry it out. An error message that accuses the wrong layer costs a debugging session.

**An early-exit branch inside a render function leaves the node unappended.** In
`build → try { draw } catch { fallback } → append`, a `return` inside the try skips the
append and renders nothing at all — worse than the wrong render it replaced. Use `else`,
not `return`, when the shared append sits after the branch.

**A confirmation must not be drawn into the content it reports on.** A navigation verdict
appended to the same container as the agent's drawings made an *empty* drawings pane render as
`hud navigation / pane: panels / read-back: open=true` — so asking for the drawings pane opened
a pane whose only content was its own confirmation, and an operator reads that as a broken
pane. The verdict is a record of what the agent DID; the content is what it DREW. Two meanings,
two containers: audit lines go to their own bounded strip, and the content container stays
empty when there is nothing in it. Ask "is this the same *kind* of thing?" before appending.

## Gate every surface with jsdom

Boot the real page with every `/ui/*` tag resolved from disk and a scripted `fetch`:

```js
const resources = { interceptors: [requestInterceptor((request) => {
  const url = new URL(request.url);
  if (!url.pathname.startsWith('/ui/')) return new Response('', { status: 404 });
  const file = path.join(ASSETS, path.basename(url.pathname));
  return new Response(fs.readFileSync(file), { headers: { 'Content-Type': type } });
})] };
new JSDOM(page, { runScripts: 'dangerously', resources, beforeParse(w) { w.fetch = stub; } });
```

Assert **behaviour, not structure**: a directory row expands and opens no document; save
posts to the approval route carrying the digest; a queued write is not called saved;
stdout/stderr/exit all render; a refused file explains itself.

The gate earns its keep by failing: it caught the phantom `tab.dirty` twice, a missing
`deltas` field, and a module publishing `ZeonIde` while the surface looked up
`ZeonIdeCore` (an empty object, so no editor was ever constructed).

### A batch loop over many suites core-dumps, and reports it as real failures

Running twenty-plus jsdom suites back to back in one shell loop makes V8 abort
intermittently, and it is a **different suite each run**. Every suite passes in isolation,
nothing appears in `dmesg`, and free memory stays high — so it is sequential process
accumulation, not a kernel OOM and not a regression.

The damage is not the crash, it is the verdict shape: `2 suites failed` from a batch loop
is indistinguishable from two real regressions. That blocks a good merge on an environment
quirk, and worse, teaches you to wave off a genuine failure as noise.

Ship a runner that separates the two, and drive gates through it instead of an ad-hoc
loop. Retry a crashed suite once, alone, after a pause; a deterministic failure fails
twice, a load crash passes on retry:

```bash
# tests/run-suites.sh — non-zero ONLY on a suite that fails both attempts
for suite in *.test.js; do
  first=$(timeout 300 node "$suite" 2>&1 | tail -1)
  verdict_ok "$first" && { pass=$((pass+1)); continue; }
  sleep 3
  second=$(timeout 300 node "$suite" 2>&1 | tail -1)
  verdict_ok "$second" && flaked=$((flaked+1)) || failed=$((failed+1))
 done
```

Print `FLAKED` rather than swallowing it, so the noise stays visible without being fatal.
Give the runner a per-suite `timeout` and `NODE_OPTIONS=--max-old-space-size` headroom; a
suite with no watchdog hangs the whole loop, which is how the crash gets misread as a hang.
Never report a batch-loop verdict to the owner as test status.

## Before building a UI capability, grep the server for the route

A route can be fully implemented, tested, and documented in its own comments while nothing
in the client ever calls it — so the capability looks absent and gets rebuilt. A
session-interrupt endpoint existed with three distinct outcomes and a note explaining them,
yet there was no API method and no control, and the owner reported the feature as missing.

```bash
grep -nE '\("(GET|POST)", "/api/' src/service.rs | grep -i '<noun>'
grep -rn '<noun>' assets/                # a route with no client hit is wiring work only
```

When the route exists, the remaining work is three pieces, not a new endpoint: an API-layer
method, a control whose position does not move (put Stop in the Send slot), and a
busy-state toggle. Then handle the race honestly — a `no_turn` answer means the turn
finished between click and request, which is `that turn had already finished`, not an error.

The same grep applies to list routes: an endpoint that returns a structured report with
states and reasons is worth rendering rather than re-deriving in the client.

## Test the pure half separately

Put highlighting, the tab model and markdown in `*-core.js` with no DOM access; let the
surface own only DOM and transport. Pure functions get table-driven tests; the surface
gets one jsdom gate. A module that needs a DOM to test its string handling will not be
tested.

A markdown renderer is the canonical example: it is a pure DOM builder with no knowledge
of the console, so it is testable against a bare fragment. The block-parsing order, table
rules, the inline-span XSS posture and the jsdom loading trap are in
`references/markdown-rendering.md` — read it before writing or repairing one, rather than
re-deriving the block loop.

## Derive membership from the one source of truth, never restate a subset

`isSettingsSectionName(name)` compared against three literal strings while the settings
schema declared six sections. The other three hashes (`#model`, `#runtime`, `#deployment`)
fell through the router to the **chat** view, so a bookmark or a `render_panel` event naming
one landed on the conversation instead of the section it asked for. Nothing errored; the
route silently rendered the wrong thing.

Any predicate that answers "is X one of the Y's" must iterate the array that defines the
Y's:

```js
function isSettingsSectionName(name) {
  for (var i = 0; i < SETTINGS_SECTIONS.length; i++) {
    if (SETTINGS_SECTIONS[i].id === name) return true;
  }
  return false;
}
```

Tautology, not style: a hard-coded subset is a second definition that drifts the moment a
section is added. And because the failure mode is a *wrong render* rather than an error, the
only way to catch it is a gate that walks **every** declared id and asserts its route — a
suite checking the three that already worked passes against the bug. Mutation-prove it by
restoring the literal list and watching the six-id loop fail.

### The view router has FOUR lists that must agree, and a missing key renders chat

One layer out from the predicate above. A surface is reachable only when four separate lists
agree, and three can all be present while the fourth is missing:

```
nav link   [data-ms-nav="x"]     section  [data-ms-view="x"]
VIEWS      VIEWS = { x: {title, sub} }     SETTINGS_SECTIONS ids
```

The nav link, the `<section>`, and a working loader all existed for one surface, and clicking
it painted the **conversation**:

```js
return VIEWS[hash] ? hash : 'chat';   // unknown hash is not an error — it is chat
```

So the click did something, looked like the app working, and read to the owner as "this
feature was never built" rather than "this is one map entry short".

- **A nav click must never fall back silently.** `: 'chat'` is right for a garbage hash and
  wrong for a declared one, and nothing at runtime tells them apart. Gate it: walk every
  `[data-ms-nav]` and require each to be a `VIEWS` key or a `SETTINGS_SECTIONS` id — and run
  it **both** directions, because a `VIEWS` key with no section renders blank and a section
  with no nav link is dead markup.
- **A loader that bails on a missing host is the second half of the same bug.**
  `var host = $('x-host'); if (!host) return;` absorbs the fault: it decides there is nowhere
  to draw and vanishes, leaving the previous view on screen. A genuinely missing host means
  the served page is malformed, which deserves a console report, not silence.
- **Mutation-prove by deleting the map entry, not by reading the gate.** The resulting
  failures must *name the symptom* — `nav link #x resolves to a surface [NEITHER — this click
  silently lands on chat]` still means something in six months; `expected true, got false`
  does not.

When a surface "doesn't exist" in the UI, check the four lists before building anything. The
feature is usually one map entry short.

Reading the source is not enough to decide which list is short either: a `grep '"plugins"'`
finds the loader call and reads exactly like a nav registration. Enumerate the lists
structurally (parse `[data-ms-nav]` and `[data-ms-view]` out of the served HTML, the `VIEWS`
keys and `SETTINGS_SECTIONS` ids out of the shell) and compare the sets.

## Hiding a region: an animation's final keyframe outranks your rule

`body:not(.rails-on) .rail { opacity: 0 }` does nothing when the element also carries
`#rail-l { animation: slide-l 0.8s ease 0.3s both }`. Animation declarations win over normal
declarations regardless of specificity, and `both` holds the final keyframe forever — so the
panel stays fully visible while the rule reads correctly and Computed shows your opacity
being overridden.

Measured: a chat panel was floated right and the six rail cards were meant to disappear,
`opacity 0` was written on `.rail`, and both rails still computed `opacity: 1,
transform: matrix(1,0,0,1,0,0)` because their ID-specific animations were still filling.

- **Name the element's own selector, not a shared class, when hiding something animated.**
  `#rail-l, #rail-r` in the rule is not stylistic duplication — it is the only specificity
  that beats a keyframe. Comment *why*, or the next editor "tidies" it back to `.rail`.
- **Neutralise the animation explicitly**: `animation: none` in the same rule. Overriding
  `opacity` alone leaves the transform keyframe running and the element still occupying
  layout in a transitional position.
- **Prove the hide by computed value, never by the rule's presence.** Read
  `getComputedStyle(el).opacity` for every hidden region and require `0`; a stylesheet that
  merely contains the declaration is not evidence.

### `opacity: 0` is hiding, not removal — say which you did

Hiding keeps the markup, the DOM ids the scripts read, and the reachability of every field
(`#kv-requests`, `#feed`). That is usually correct: a `body.<state>` class can bring the
region back and no reader has to change. But it is a different promise from deletion, and
the owner will reasonably assume "gone" means the code is gone. State explicitly that the
markup remains and what toggles it, or rip it out — do not leave the ambiguity.

## A computed-style probe cannot see a ::before or prove a fix

Two related traps, both producing confident false findings:

- **Active-state indicators drawn with `::before` are invisible to `getComputedStyle(el)`.**
  A settings nav whose active marker is a `::before` accent bar reads as "no active state"
  from a property probe. Read `getComputedStyle(el, '::before')`, or measure the rendered
  pixels.
- **A claimed paint fix must be proven by sampling the image.** A dialog whose panel was
  `background: transparent` showed the page through itself. The proof is not the stylesheet —
  it is the same pixel in both captures:

```python
from PIL import Image
for f in ("before-dialog.png", "after-dialog.png"):
    px = Image.open(f).convert("RGB").getpixel((w // 2, h // 2))
    print(f, px)   # rgb(6,8,14) page-through  ->  rgb(13,18,32) --ms-surface-1
```

  Quote the two colours. "The token is now defined" describes intent; the sampled value
  describes what an operator sees.
- **A token referenced but never defined renders as transparent, silently.** When several
  sheets use `var(--ms-surface-1)` and nothing defines it, every one of those surfaces
  computes `background: transparent` and reads as a hole in the layout. Grep the sheets for
  `var\(--` and confirm each name has a defining `:root` block before trusting any surface
  that looks see-through.
- **Wait for the transition before measuring it.** A pane mid-open computes `opacity: 0` for
  its 240ms entrance, so a probe that reads the instant the class lands reports the pane as
  invisible and blames a defect that is not there. Sleep past the declared transition (read the
  duration from the rule, or just 1s) before sampling `opacity`/geometry, and never "fix" an
  element that was simply still animating.

## One page, several `<script>` blocks: a function is not visible outside its IIFE

A single-file surface is assembled from many `<script>` blocks, and an IIFE in one block can
see nothing in another. `hudCloseDraft` was defined inside an arrow IIFE spanning one block
(~7180–9444) and called from an earlier block (~2169–2368): every landed reply threw
`ReferenceError: hudCloseDraft is not defined` **before** `say()`, so no answer bubble was
created and nothing was spoken. The turn did not error visibly and did not appear — a
completed reply was silently swallowed, which an operator reads as "the agent is broken"
rather than "the UI is broken".

Invariant: **a rendering path may only call a helper that is global, or republished onto
`window`.** Publish from inside the owning IIFE so exactly one owner holds the state:

```js
(function () {                                     // the block that OWNS the draft
  function closeDraft() { /* … */ }
  if (typeof window !== 'undefined') window.closeDraft = closeDraft;
})();
// …and from the OTHER block, call it guarded:
if (typeof window.closeDraft === 'function') window.closeDraft();
```

Guard the call site too: if the closer is absent the reply must still land, because the
draft is a visual duplicate of the answer, not a precondition for it.

When auditing such a page, map every block's line ranges and hunt the pattern — *identifier
used in block X whose enclosing IIFE never defines it and no global publishes it.* A grep
that finds a definition somewhere in the file proves nothing about the block that calls it;
`node --check` cannot see it either, because each block parses cleanly on its own.

### The same class hits the standalone assets, and short helper aliases are how it hides

A second live instance of this exact bug existed in `zeon-main-shell.js` — a *separate file*,
not a block of the page — which called `one('.ms-shell')`. `one` is a local alias for
`querySelector` defined inside a different IIFE in the page. The consequence was the nav
**rail toggle**: dead on every click, with no error visible to an operator beyond a button
that does nothing.

So audit every asset that mounts into the page, not just the page's own script blocks. The
identifiers to scan for are the **short aliases** — `one`, `two`, `$`, `$$`, `doc`, `el`,
`qs` — because they look like language builtins and read as obviously available. Whatever the
page's IIFE happens to name its selector helpers is exactly what the other files will assume:

```bash
grep -nE "\b(one|two|\$\$?|doc|qs|qsa)\(" assets/*.js | grep -v '"use strict"'
# for each hit, find the definition and confirm it is reachable from that file's scope
```

Prefer the long form in any file that is not the IIFE that defines the alias —
`document.querySelector('.ms-shell')` cannot be shadowed and cannot go stale.

### A decorator on the published export does not intercept internal calls

The sibling failure to the one above, and it is worse because there is no error at all.
One block publishes `window.ZeonShell = { renderPanelEvent }`; a later block wraps it to add
behaviour (`nav` events open a pane instead of being drawn); and then the **live event
handler calls its own block-local `renderPanelEvent`** — the original. Every event off the
stream bypasses the wrapper and falls through to the un-decorated path.

Measured: the wrapper was correct and worked when called directly, so a probe that
hand-dispatched `window.ZeonShell.renderPanelEvent(ev)` passed and reported the capability
fixed, while the real stream still produced `unreadable panel — unknown render kind` on the
owner's screen. The probe and the product used different entry points.

- **Internal call sites must resolve through the published entry, at call time:**
  `var fn = (window.ZeonShell && window.ZeonShell.renderPanelEvent) || renderPanelEvent; fn(env);`
  A local-first call, or a binding captured at definition time, both defeat a decorator.
  The wrapper delegates non-matching events back to the original, so this cannot recurse.
- **Prove a hook with the transport, not a direct call.** Driving the real path (send the
turn from the page's own composer and read the resulting DOM) is the only test that
distinguishes "the hook works" from "the hook works when something calls it". A direct
dispatch is a unit test of the hook, never of the wiring.
- **Grep for a second entry point before believing a wrapper is universal:**
  `grep -n '<handlerName>(' assets/*.html assets/*.js` — a bare call inside the block that
owns the original is the bug. Two call sites, one decorated and one not, is the shape.
- **When several surfaces host the same event, check each.** A page with no decorator at all
  needs its own honest branch, not a fall-through into the renderer that will refuse the kind
  and blame the content (see the refusal rule below).

## A gate whose comment explains what it cannot test is a gate that never ran the path

`zeon-hud-live` asserted the draft's *shape* and carried a comment saying the reply path
"needs a live turn transport". It did not need one — the bridge's own send entry point was
reachable and the orb was already stubbed. Because the path never ran, it passed for months
against a fatal `ReferenceError` (above). Read test comments for the phrase "cannot test
here"; each one marks an untested path. Assert the invariant that would break instead of the
shape that survives — here, "the closer is reachable from the reply path's scope" and "no
bare `closeDraft()` call exists anywhere" both fail against the broken code.

## HUD redesign invariants (JARVIS command deck)

The HUD's design goal is the best interactive immersive agent experience: a full-screen orb as the instrument, controls on the left edge, transcript floated on the right. Any redesign pass must preserve these, because each was measured against the live surface:

- **Three non-overlapping regions.** Controls (left rail), orb (centre, full-bleed canvas), transcript + composer (right, matched widths). Never put controls and composer in the same visual band — they read as one toolbar. When a popup opens from the rail, it must sit beside the rail (`left: 232px` at a 200px rail), never back at the old bottom-right dock position.
- **Unified tokens, not independent ids.** One accent hue (`--oc`, rewritten per orb lane); every other colour derives from it. Radius/padding/gap/shadow come from a small scale (`--r-sm/md/lg`, `--pad-panel/card`, `--gap`, `--glow`, `--raise`) — adding a surface means reading the scale, never inventing numbers. Controls indexed by raw px values are the failure shape.
- **No duplicate rules that override layout.** HUD CSS is append-heavy: an earlier `.dock { flex-direction: column }` silently loses to a later `.dock { flex-direction: row }` — same selector, last wins. When changing layout, grep for *every* rule with that selector and fix or delete the stale copies; a redesign that only edits the first match ships half-applied. Same for `.dockbtn` — a regex against `\.dockbtn \{` also matches `.dockbtn svg`/`.dockbtn kbd`, so match the full selector line.
- **Motion is one ease, 180–380ms.** `--ease` everywhere; entrances answer clicks (panel sweep, menu slide-in, bubble rise) but never gate state commits — a failed action must not read as a success animation. `prefers-reduced-motion` disables both.
- **Rails hidden ≠ markup removed.** `#rail-l`/`#rail-r` compute `opacity: 0` via the ID-specificity/`animation: none` rule; the cards, KV ids and feed that scripts read stay in the DOM. Say which you did when reporting. To hide an animated region, name its own selector and neutralise the animation — the animation-fill trap above.
- **Messages never scroll (HUD included).** The same rule as the console: `.b { overflow-y: visible; overflow-wrap: anywhere }`, no per-message `max-height`/`overflow-y: auto`. The only documented horizontal exception is `.md-table-wrap { overflow-x: auto }` so a wide table never makes the transcript scroll sideways. Prove with the scroller enumeration probe.

### The design standard: study the reference RENDERED, then match its discipline

When the owner names a reference and says "this standard", the extracted text is useless — it
describes *features* (layer toggles, a time scrubber) and says nothing about *craft*. Render the
page over CDP at two widths and read computed styles:

```js
// type scale actually in use, with tracking and transform
Object.keys(seen).sort()           // fontSize / fontWeight / fontFamily / letterSpacing / textTransform
// surface treatments: fill + radius + blur + border, grouped by frequency
// accent inventory: count every non-grey colour, sorted descending
```

That census is what tells you the reference uses **one** material, and which single hue is
dominant. Four lessons it reliably yields:

- **ONE material for every panel.** One fill, one hairline, one blur radius, one small radius
  scale, reused by topbar, dock and every pane. Measured on this HUD: 27 panes had four
  near-identical fills and five border alphas, so components that belonged together looked
  unrelated. After: 27 panes on `rgba(10,12,17,0.86) | blur 14px | r 12px | hair 0.13` — one
  identical recipe. Verify with the same census and expect a single line with a large count.
- **One dominant accent, three ranked SEMANTIC satellites.** Not a palette of pretty colours:
  structure / landmark / secondary, each with a meaning. This HUD's orb hue stays dominant
  because it is rewritten per frame — a live hue is a stronger idea than a fixed palette, so
  keep it and rank everything else under it.
- **Tracking is the difference between an instrument and a web page.** Negative on the body
  (`-0.012em`), wide on labels (`0.16em` uppercase), zero plus `tabular-nums` on every number
  the operator compares. Proportional digits make two readings of the same value jitter against
  each other, which reads as instability.
- **Do not copy the reference's density.** A 10px astronomy explorer is not a voice console read
  at arm's length across 27 panes. Take the discipline — one material, ranked accents, tracking —
  and keep the size that fits THIS surface's job. Say which parts you deliberately did not take
  and why; the owner is judging judgement, not fidelity.

### The instrument rule: a gauge reads a real magnitude or it is decoration

When a surface contains a gauge, orb, ring, sparkline or meter, **bind it to a value the
deployment actually reports**, and apply the discipline the film-HUD designers state plainly:
*every number means something*. A ring with invented length teaches the operator to stop
looking at gauges, which is worse than drawing nothing at all.

- **An unknown is drawn as ABSENT, never as zero.** "I do not know" and "nothing" are
different facts. If the context-window size is not published, the context ring renders no arc
rather than an empty one; the ring function returns before stroking when the value is `null`.
- **Refuse to fabricate a figure.** If the wire reports tokens but no price, there is no cost
ring — say why instead. The one thing an instrument must never do is invent a number that
looks authoritative.
- **Source each ring from the read that already exists.** Tools from the catalogue the tools
  pane lists; skills from the library the agent actually reads (not a synthesis-status route
  that reports something else); live tool calls counted **off the event stream**, because the
transcript is only written when a turn ENDS and a ring fed from it sits at zero for the whole
time the operator is watching.
- **The frame is still; only data moves.** A bezel or outer ring that animates regardless of
  state makes every real change indistinguishable from idle drift. Keep exactly one slow
  ambient element so the surface never looks frozen, and make every other motion a value
  changing.
- **Hue carries phase, one form carries the state.** Taken from the voice-orb lineage: a person
  learns one shape and reads listening/thinking/speaking/interrupted off colour, so the states
  never look like different interfaces.

- **Prove the binding separately from building it.** A painted canvas proves nothing about
  whether it encodes data; a byte diff with the ambient animation frozen is the proof, and
  three geometric probes that each look reasonable measure the wrong thing. Recipe and the
  three failure shapes: `references/canvas-instrument-measurement.md`.

**Prior skill text and any earlier redesign are inputs, not the spec.** The owner's stated
vision for the surface is the acceptance bar; "the skill says so" is not a defence, and neither
is a convention inherited from a template or a previous pass. When the owner redirects the
vision mid-flight, these invariants are what must survive — not the layout that happened to
satisfy them last time.

### Measuring a redesign (do not infer from CSS)

After a HUD change: build `-p zeon-cli --bin zeon`, syntax-check every inline `<script>` block (write blocks to temp files — `node --check /dev/stdin` cannot read a pipe), deploy with a named rollback, then over CDP measure `getBoundingClientRect()` + `getComputedStyle` for deck, composer, conversation, topbar and presence chip; assert rails at `opacity 0`; open More and a pane and measure those too; screenshot; sample pixels; run the HUD jsdom suites (`bash run-suites.sh zeon-hud`). Report geometry, not adjectives.

## A probe that reports failure on working code is a finding about the probe

This session produced **five** false negatives across five features, each wearing a different
disguise. Every one sent time into "fixing" code that already worked. The tell is identical each
time: a measurement returns something suspiciously uniform (all values equal, all zero, all
instant), or an "impossible" state (a partial arc that lights every angle).

| symptom | the real cause |
|---|---|
| every pipeline measures 3-16 ms and decodes 24 bytes | bare `fetch` against a bearer-only route returned a 401 body — check `content-type` and byte count before timing |
| page renders nothing at all, no composer, no session | the page itself is gated: `GET /` redirects to login without a cookie, and a browser cannot send a bearer on a navigation. A browser harness must set the cookie BEFORE the first request |
| three different values all report `9724` | downscaled a non-square canvas into a square, blurring 2px rings into the glow |
| a partial arc lights `180/180` angles | low luminance threshold caught the full-circle track behind each gauge |
| `opacity: 0` on a pane that is open | sampled mid-transition; wait past the declared duration |

**Rules that prevent the whole class:**

- **A uniform result across varying inputs means the probe is not seeing the variable.** Before
  believing "the feature does nothing", change the input in a way that MUST change the output and
  confirm the probe notices *something*.
- **Sanity-check the payload before timing it.** For audio/binary: assert `content-type` and a
  plausible byte count. A 24-byte "audio" body is an error document.
- **A harness that authenticates differently from the product measures the harness.** Use the
  page's own transport (`ZeonHudTransport.fetch`, which attaches the bearer from
  `localStorage['zeon_token']`), and seed that key before navigating.
- **Say which probe was wrong, and fix the probe — not the working code.** Three consecutive
  false negatives would otherwise read to the owner as three failed fixes.
- When a `MediaSource`/`onplaying` wait hangs in headless, bound every await with a timeout and
  report "did not start" rather than letting the harness hang; the hang is not evidence.

## Verify before claiming

1. `node --check` every asset.
2. Run the jsdom gate — and **mutation-prove it**: revert the fix, watch the check fail,
   restore it. A gate that cannot fail is decoration.
3. Build, deploy, then measure the live surface over CDP.
4. **Render the surface you just fixed before reporting it fixed, on a COLD load at the
   deep link — not only via the nav click or a warm tab.** Two defects survived a full
   green gate suite and were caught only by screenshotting the claim:
   - a surface whose data came from a loader that only ran when a *different* view had been
     opened first, so a fresh deep link rendered "not offered" and its own rail link was
     dead until someone visited the other view;
   - a probe that returned `paneFrame: false` with zero rows while every unit gate passed.

   Assert a state count, not a `200`: `paneNavLinks: 1, pluginRows: 6, chips: 3` is the
   finding; "the page loaded" is not. If a probe returns zeros, suspect AUTH before
   suspecting the feature — a panel that could not read its data renders its error state and
   looks exactly like a rendering bug.
5. **Verify deployment by hashing the SERVED asset against the file on disk, not the binary.**
   Assets are baked in with `include_str!`, so a Rust-unchanged rebuild reproduces the exact
   same binary hash: `sha256(/proc/<pid>/exe) == sha256(target/release/zeon)` is satisfied by
   both a fresh deploy and an old process running identical bytes. In one pass that check
   passed while a "not deployed" report was already on its way to the owner, and the fixes
   had in fact been live for two minutes. The only check that answers "is my asset change in
   front of an operator" is the served bytes:

```bash
T=$(grep -oE 'ZEON_SERVER_TOKEN=.*' ~/.zeon/token.env | cut -d= -f2-)
curl -sk -H "Authorization: Bearer $T" https://<host>/ui/<asset>.js | sha256sum | cut -c1-16
sha256sum crates/zeon-server/assets/<asset>.js | cut -c1-16      # must be identical
# and prove the FIX is present, not merely that some file is served:
curl -sk -H "Authorization: Bearer $T" https://<host>/ui/<asset>.js | grep -c "<fixed-form>"   # >=1
curl -sk -H "Authorization: Bearer $T" https://<host>/ui/<asset>.js | grep -c "<buggy-form>"   # ==0
```

   Cross-check the process start time against the commit time (`ps -o lstart= -p <pid>` vs
   `git log -1 --format=%ci`) — a process younger than the commit cannot contain it, and one
   older than the asset mtime can still contain it because the assets were on disk before the
   build. Neither timestamp is the verdict; the served hash is.

## Pitfalls

- A `-p <crate>` check hides consumers in other crates. Run
  `cargo check --workspace --all-targets` before believing a compile.
- Adding a field to a widely-used config struct means editing every literal; enumerate
  them from the compiler, and never insert with a regex that can match a function
  signature (`async fn run_on_slot(...) -> ... {`).
- An existing gate asserting the OLD mount path fails when a surface is replaced. Correct
  the assertion to describe reality, or delete it with a comment saying what ended —
  never weaken it into passing.
- Beware grep for a library name: `ace` matches `workspace`, `surface`, `replace`.
  Use whole-word or identifier-shaped patterns when checking for vendored code.
- **Confirm which asset a route actually serves before editing it.** `/` is not
  `zeon.html`: the dispatch arm reads `body: ui::MAIN_PAGE`, and `MAIN_PAGE` is
  `include_str!("../assets/zeon-main.html")`, while `zeon.html` (`ZEON_PAGE`) is `/console`.
  Two files with similar names, one of them unreachable from the route you were asked about.
  Resolve it as `grep -nE '"<route>"' src/service.rs` → the `ui::<CONST>` → the
  `include_str!` path, and confirm against the served bytes, before spending a build on a file
  no operator will see.
- **Navigate a capture tab only AFTER the CDP client is attached and configured.**
  Creating a tab directly on the `https://` URL (`PUT /json/new?<url>`) navigates before
  `Security.setIgnoreCertificateErrors` can land, so every capture becomes Chrome's
  `ERR_CERT_AUTHORITY_INVALID` interstitial — a real-looking browser page that OCRs as
  chrome and passes a file-size sanity check. Open `about:blank`, set ignore-cert + cookie
  + viewport, *then* `Page.navigate`, one fresh tab per capture. Befittingly, several
  "before" screenshots in one review were interstitials rather than the console, and
  conclusions were drawn from them for hours; when a capture looks suspiciously sparse or
  low-contrast, OCR it for the error string before trusting it.
- A long-lived tab holding an open `EventSource` wedges `Page.captureScreenshot`, and so
  does `location.reload()` while one is open. Fresh tab per capture; seed `localStorage`
  on a trivial route first, then navigate once to the target.
