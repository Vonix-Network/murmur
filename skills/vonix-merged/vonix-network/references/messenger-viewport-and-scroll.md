# Messenger frontend — viewport, scroll, and rerender discipline

When `messenger.vonix.network` (or any other full-shell Venary SPA — `admin.html`,
`discord.html`, future shells) reports layout or interaction bugs, this file
covers the recurring fix patterns. The messenger SPA is vanilla ES-modules
served from `/var/www/VenaryService/public/` — frontend-only edits are picked
up on next request, **no service restart needed**. Hard-refresh the client
(Ctrl+Shift+R) to bust cache.

Key files:
- `public/messenger.html` — SPA shell
- `public/css/messenger.css` — all messenger-only styles
- `public/js/messenger/app.js` — boot, router subscriber, `rerender()` loop
- `public/js/messenger/views/thread.js` — message list + bubble actions
- `public/js/messenger/store.js` — observable state; `subscribe()` triggers `rerender()`

The store-driven rerender model is the source of most "feels janky" bugs:
every reaction toggle, typing event, read-receipt, presence change re-renders
the whole thread view. Anything that resets DOM-local state (scroll position,
focused element, open popovers) on rerender is a footgun.

---

## Pattern 1 — viewport lock + inner-column scroll (the `min-height: 0` trap)

**Symptom:** "Not locked to viewport", "messages don't scroll", "page won't scroll",
"composer is below the fold."

Full-shell SPAs in VenaryService follow this skeleton:

```
body.is-in-messenger    { overflow: hidden; height: 100% }   ← page-level clip
#messenger-root         { height: 100dvh }                   ← viewport cap
  .msg-shell            { display: grid; height: 100% }      ← 3-column grid
    .msg-thread         { display: flex; flex-direction: column } ← inner flex
      .msg-thread__list { flex: 1 1 auto; overflow-y: auto } ← scrollable region
      [composer]        { flex: 0 0 auto }
```

Goal: viewport is locked, only `.msg-thread__list` (and `.msg-sidebar__list`)
scrolls. Everything else stays put.

**The bug:** Grid items AND flex items have a CSS-spec default of
`min-height: auto` / `min-width: auto` — they refuse to shrink below their
content's intrinsic size. So when the message list grows past the viewport:

- `.msg-thread__list` inflates to fit all messages instead of activating its scrollbar
- That inflates `.msg-thread` past its grid track
- That inflates `.msg-shell` past `100dvh`
- `#messenger-root` is `100dvh` but the shell pushes through it
- `body { overflow: hidden }` means the page can't scroll either
- **Result: totally unscrollable. Composer offscreen.**

**The fix:**

```css
#messenger-root {
  height: 100vh;
  height: 100dvh;
  overflow: hidden;            /* defensive cap */
}

.msg-shell {
  display: grid;
  grid-template-columns: var(--msg-left-w) 1fr var(--msg-right-w);
  height: 100%;
  min-height: 0;               /* ← critical */
  min-width: 0;
}

/* Grid tracks must allow shrinking so inner flex children can scroll
   instead of pushing the shell past the viewport. */
.msg-shell > .msg-sidebar,
.msg-shell > .msg-thread,
.msg-shell > .msg-details { min-height: 0; min-width: 0; }
```

**Mental model — when to reach for this:**

1. A `100vh`/`100dvh` viewport-locked root
2. Nested grid OR flex layout
3. A deep descendant declared `flex: 1 1 auto; overflow-y: auto` that "should" scroll
4. Bug presentation: scrollbar never appears, content blows past the viewport,
   or composer/footer drifts offscreen

The reflex fix is `min-height: 0` on every ancestor between the viewport-cap
and the scrollable region. Don't waste time on `height: calc(100vh - <header>)`
math — that's papering over the actual root cause.

---

## Pattern 2 — scroll preservation on rerender (don't yank the user)

**Symptom:** "Reacting to a message scrolls you to bottom of chat." Same for
typing events, presence changes, anything that fires `rerender()`.

**Cause:** `thread.js`'s `renderThread()` was doing
`requestAnimationFrame(() => { list.scrollTop = list.scrollHeight; })`
unconditionally on every render unless `_preserveScroll` was set (which only
happened on "load older"). Every store update → full rerender → scroll jump.

**Fix** — stash-based preservation. The parent container (`.msg-thread`)
carries `_listScrollStash = { top, atBottom }`, updated via a passive
`scroll` listener on `.msg-thread__list`:

```js
const stash = parent._listScrollStash || { top: 0, atBottom: true };
if (opts._preserveScroll) {
  requestAnimationFrame(() => { list.scrollTop = stash.top; });
} else if (stash.atBottom) {
  // Pin-to-latest when user was already at bottom — new messages still snap.
  requestAnimationFrame(() => { list.scrollTop = list.scrollHeight; });
} else {
  requestAnimationFrame(() => { list.scrollTop = stash.top; });
}
list.addEventListener('scroll', () => {
  const atBottom = (list.scrollHeight - list.scrollTop - list.clientHeight) < 80;
  parent._listScrollStash = { top: list.scrollTop, atBottom };
}, { passive: true });
```

80px "at bottom" threshold — generous enough that clicking a reaction near
the latest message still pins, strict enough that reading scrolled-up doesn't
yank you down.

**Generalises to any rerender-on-state-change list view** — apply the same
shape to conversation sidebar, search results, etc., when "list rebuilds and
loses position" complaints come up.

---

## Pattern 3 — reply quote tab → jump-to-message

**Symptom:** "Reply window isn't clickable to go back to replied chat message."

**Implementation:** In `thread.js`'s `renderBubble`, the `.msg-msg__reply` div
needs `role="button"`, `tabindex="0"`, click + Enter/Space handlers that fire
an action through the existing `onAction` callback chain. The new action
routes to `handleBubbleAction` → `opts.onJumpTo(targetId)` →
`jumpToMessage(targetId)` in `app.js`:

```js
function jumpToMessage(targetId) {
  const list = document.querySelector('#messenger-root .msg-thread__list');
  const target = list?.querySelector(`[data-id="${CSS.escape(String(targetId))}"]`);
  if (!target) {
    Toast.info?.('Earlier message — load older to jump there.');
    return;
  }
  const listRect = list.getBoundingClientRect();
  const tgtRect = target.getBoundingClientRect();
  const offset = (tgtRect.top - listRect.top) - (list.clientHeight / 2) + (tgtRect.height / 2);
  list.scrollTo({ top: list.scrollTop + offset, behavior: 'smooth' });
  // Critical: update the stash so the next rerender doesn't bounce us back.
  list.parentNode._listScrollStash = { top: list.scrollTop + offset, atBottom: false };
  target.classList.remove('is-flash');
  void target.offsetWidth;            // force reflow → restart animation
  target.classList.add('is-flash');
  setTimeout(() => target.classList.remove('is-flash'), 1600);
}
```

CSS:
```css
@keyframes msg-flash {
  0%   { background: var(--accent-soft); box-shadow: 0 0 0 2px var(--accent); }
  100% { background: transparent;        box-shadow: 0 0 0 0 transparent; }
}
.msg-msg.is-flash { border-radius: var(--radius-md); animation: msg-flash 1.6s ease-out; }
```

**Pitfall**: `void target.offsetWidth` is mandatory to restart the animation
when the user spams the reply tab — without it, re-adding the class on an
already-animated element is a no-op.

**Pitfall**: if the replied-to message is older than the loaded window,
`querySelector` returns null. Toast-and-bail is correct UX; the long-term fix
is a `/messenger/conversations/:id/messages?around=<msgId>` endpoint that
loads N before + N after the target.

---

## Pattern 4 — emoji picker popover (vs hardcoded thumbs-up)

The original `quickReact()` in `app.js` was a v1 stub that always toggled 👍.
Real picker is `position: fixed`, anchored above the React button (flips below
if no room), viewport-clamped, z-index 9999, dismissable on outside click +
Esc + scroll + resize.

Curated presets: `['👍', '❤️', '😂', '😮', '😢', '🙏', '🔥', '🎉', '👀', '🚀']`
plus a `＋` button that prompts for custom emoji input and takes the first
grapheme cluster via `Intl.Segmenter` (handles ZWJ-joined emoji like 👨‍👩‍👧
correctly, falls through gracefully on older browsers).

CSS classes: `.msg-react-popup` + `.msg-react-popup__btn`. See `css/messenger.css`.

**Pitfall**: dismiss handlers must be attached on `setTimeout(..., 0)` after
`document.body.appendChild`, not synchronously — otherwise the click that
opened the picker bubbles up to the just-attached `mousedown` listener and
closes it instantly.

**Pitfall**: the picker is `position: fixed` (not `absolute`), so it stays
anchored to viewport coordinates. That means it should dismiss on `scroll`
(any scroll, capture phase) since the anchor element can move out from under it.

**Grapheme-cluster trick** for any user-typed emoji (status text, custom
reactions, etc.):

```js
const seg = new Intl.Segmenter(undefined, { granularity: 'grapheme' });
const first = seg.segment(input.trim())[Symbol.iterator]().next().value;
const emoji = first ? first.segment : input.trim();
```

Wrap in try/catch for browsers older than Safari 14.1 / Firefox 125.
Fallback to raw `.trim()` is fine.

---

## Verification — no-auth harness pattern

`messenger.vonix.network` redirects logged-out visitors to home-site login,
so you can't just `browser_navigate` to the live URL and see the layout.
**Don't login as hermes-admin and drive the real app** for frontend bugfixes:
token-in-argv is a secret-policy hazard, full app boot is slow and flaky
headless, and there's no need.

**The pattern**: drop a one-off test page under `public/_test-<topic>.html`
that loads the real production CSS/JS against a stub store via an importmap
shim. nginx serves it without auth because it's a static file under `public/`.
The real CSS + JS run against synthetic data you control.

**For CSS-only / layout bugs** — minimal harness:

```html
<!DOCTYPE html>
<html lang="en" data-theme="amethyst">
<head>
<link rel="stylesheet" href="/css/base/reset.css">
<link rel="stylesheet" href="/css/base/tokens.css">
<link rel="stylesheet" href="/css/messenger.css">
<link rel="stylesheet" href="/css/themes/amethyst.css">
</head>
<body class="is-in-messenger">
<div id="messenger-root">
  <div class="msg-shell" data-mobile-view="thread">
    <div class="msg-sidebar"><div class="msg-sidebar__header"></div><div class="msg-sidebar__list" id="sidelist"></div></div>
    <div class="msg-thread">
      <div class="msg-thread__header"></div>
      <div class="msg-thread__list" id="list"></div>
      <div style="height:56px;border-top:1px solid var(--border-1);flex:0 0 auto;"></div>
    </div>
    <div class="msg-details"></div>
  </div>
</div>
<script>
const list = document.getElementById('list');
for (let i=0; i<200; i++) {
  const d = document.createElement('div');
  d.style.padding='12px'; d.style.margin='4px 0';
  d.style.background='rgba(255,255,255,.04)';
  d.textContent='Test message #'+i+' — '+'lorem ipsum '.repeat(10);
  list.appendChild(d);
}
</script>
</body>
</html>
```

Then `browser_console`:
```js
const root = document.getElementById('messenger-root');
const list = document.getElementById('list');
({
  viewport: { w: innerWidth, h: innerHeight },
  body:  { sH: document.body.scrollHeight, overflow: getComputedStyle(document.body).overflow },
  root:  { sH: root.scrollHeight, cH: root.clientHeight },
  list:  { sH: list.scrollHeight, cH: list.clientHeight, oY: getComputedStyle(list).overflowY },
  listIsScrollable: list.scrollHeight > list.clientHeight,
  pageIsScrollable: document.documentElement.scrollHeight > document.documentElement.clientHeight,
});
```
Expected after-fix: viewport == root.cH == body.cH, `listIsScrollable: true`,
`pageIsScrollable: false`. Also poke `list.scrollTop = 5000` to confirm the
inner scroll responds.

**For behavioural bugs that need the real `thread.js`** (scroll preservation,
reply jump, emoji picker invocation) — full harness with importmap store shim:

```html
<script type="module">
  // Seed the store on window before importmap kicks in.
  window.__store = {
    activeConvoId: 'c-1',
    conversations: new Map([['c-1', { id:'c-1', kind:'dm',
      members: [{id:'u-me',display_name:'Me'},{id:'u-other',display_name:'Other'}] }]]),
    currentUser: { id: 'u-me', display_name: 'Me' },
    messages: new Map([['c-1', /* array of 120 fake messages, one with reply_to_id */]]),
    loadingMessages: new Set(), hasMore: new Map(),
    typing: new Map(), presence: new Map(), readMarkers: new Map(),
  };
</script>

<script type="importmap">
{ "imports": { "/js/messenger/store.js": "/_test-store-shim.js" } }
</script>

<script type="module">
  import { renderThread } from '/js/messenger/views/thread.js';
  window.__renderOnce = (opts = {}) => renderThread(
    document.getElementById('threadHost'),
    { onReact: (m, ev) => window.__lastReact = { msg: m, hasEvent: !!ev },
      onJumpTo: (id)   => window.__lastJump = id,
      onReply: ()=>{}, onEdit: ()=>{}, onRetry: ()=>{},
      onComposerMount: (slot) => { slot.style.height='56px'; slot.style.flex='0 0 auto'; },
      ...opts }
  );
  window.__renderOnce();
</script>
```

Store shim at `public/_test-store-shim.js`:
```js
const store = window.__store;
export default store;
export function getMessages(convoId) { return store.messages.get(convoId) || []; }
export function updateMessage(convoId, id, patch) {
  const arr = store.messages.get(convoId) || [];
  const i = arr.findIndex(m => m.id === id);
  if (i >= 0) arr[i] = { ...arr[i], ...patch };
}
export function removeMessage(convoId, id) {
  const arr = store.messages.get(convoId) || [];
  const i = arr.findIndex(m => m.id === id);
  if (i >= 0) arr.splice(i, 1);
}
```

Then drive assertions via `browser_console` async IIFEs that call
`window.__renderOnce()`, manipulate `list.scrollTop`, click toolbar buttons,
read `window.__lastReact` / `window.__lastJump`, etc.

**CRITICAL: clean up after.** The `_test-` prefix is a marker for batch cleanup:
```bash
rm -f /var/www/VenaryService/public/_test-*.html /var/www/VenaryService/public/_test-*.js
```
Public test pages = info disclosure if left running.

**Why this beats logged-in verification**:
- No auth token handling (no secret-policy risk).
- No real-store side effects (no Postgres writes from test reactions).
- Imports the real `thread.js`/`composer.js` — testing actual shipped code.
- Fast: ~200ms render, no socket.io handshake, no `/auth/me` round-trip.

Same pattern works for `admin.vonix.network` and `disadmin.vonix.network`
SPAs since they're served from the same `public/` tree.

---

## When you genuinely need auth

If a fix requires real DB state and the harness path isn't sufficient, the
`hermes-admin` superadmin account exists (see
`references/agent-admin-audit-and-health-cards.md`).

Quick token snag without leaking through tool argv:

```python
import json, subprocess, yaml
c = yaml.safe_load(open('/root/.hermes-admin-credential'))
r = subprocess.run(
  ["curl","-sS","-X","POST","http://127.0.0.1:3199/api/auth/login",
   "-H","Content-Type: application/json","--data-binary","@-"],
  input=json.dumps({"username": c['username'], "password": c['password']}),
  capture_output=True, text=True
)
tok = json.loads(r.stdout)['token']
open('/tmp/hermes-token','w').write(tok)  # mode 600
# Pass to subsequent curl via @/tmp/hermes-token, never on argv.
```

**Cloudflare `error code 1010` on `api.vonix.network`** = bot challenge from
Browserbase headless. Hit `127.0.0.1:3199` directly with `-H "Host: api.vonix.network"`
to bypass.

Clean up: `rm -f /tmp/hermes-token` after.

---

## Workflow expectation (operator standing rule)

**For frontend bug-fix tasks on Vonix surfaces** (messenger, admin, disadmin,
social, home-site): **plan → fix → verify → report**. Verification (real or
harness-based) is part of the deliverable. Reporting a fix as "done" without
proving it works is a workflow violation, even when the diff is clearly
correct on paper.

Restated explicitly by WeedMeister 2026-06-26 after this slip on the
viewport-lock fix: "When I tell you to do something like this, I expect you
to do it yourself without my approval, you plan, review, and execute."
That means: no waiting for go-aheads on operational bugfixes, AND the
verification step is non-negotiable on the way to "done."

Apply the same discipline to systemd backend edits (restart + `is-active` +
`journalctl -n20`, all three) and to nginx vhost edits (`nginx -t` + reload +
curl probe). Pattern is universal: **state the fix, show the evidence, then stop.**
