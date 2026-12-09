# Browser probe recipes

Minimal Playwright snippets. Run with `LD_LIBRARY_PATH` set if Chromium libs are
missing (see rootless setup below). Always close the browser.

## 1. What the user actually sees

```js
const { chromium } = require('playwright');
const b = await chromium.launch();
const p = await (await b.newContext()).newPage();
const errs = [];
p.on('pageerror', e => errs.push('pageerror: ' + e.message));
p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
await p.goto(URL, { waitUntil: 'domcontentloaded' });
await p.waitForTimeout(3000);
console.log(p.url(), await p.title());
console.log((await p.evaluate(() => document.body.innerText)).slice(0, 800));
console.log(errs.join('\n') || 'no errors');
await b.close();
```

## 2. Requests + failures (finds prefix/CORS bugs)

```js
const req = [], bad = [];
p.on('request',  r => req.push(r.url()));
p.on('response', r => { if (r.status() >= 400) bad.push(r.status() + ' ' + r.url()); });
p.on('requestfailed', r => bad.push('FAILED ' + r.url()));
// ...navigate...
console.log([...new Set(req)].join('\n'));
console.log([...new Set(bad)].join('\n') || 'none');
```

## 3. Theme+tokens applied?

```js
await p.evaluate(() => ({
  theme: document.documentElement.getAttribute('data-theme'),
  bg1: getComputedStyle(document.documentElement).getPropertyValue('--bg-1').trim(),
  accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim(),
  bodyBg: getComputedStyle(document.body).backgroundColor,
}));
```

## 4. Fonts really loaded?

Fonts lazy-load, so force use first, then check.

```js
await p.evaluate(async () => {
  const d = document.createElement('div');
  d.style.cssText = 'position:absolute;left:-9999px;font-size:32px';
  d.textContent = 'Probe 0123';
  for (const f of ['"Space Grotesk"','Inter','Orbitron']) {
    const c = d.cloneNode(true); c.style.fontFamily = f; document.body.appendChild(c);
  }
  await document.fonts.ready;
});
console.log(await p.evaluate(() => document.fonts.check('16px Inter')));
```

## 5. Login + cookie persistence (gate checks)

```js
await p.goto(BASE + '/login', { waitUntil: 'domcontentloaded' });
await p.waitForSelector('input[type=password]:visible');       // hidden shell inputs exist!
const u = await p.evaluateHandle(() =>
  [...document.querySelectorAll('input')].filter(i => i.offsetParent !== null)
    .find(i => i.type !== 'password'));
await u.asElement().fill(USER);
await p.fill('input[type=password]:visible', PASS);
await p.click('button[type=submit]:visible, .btn--primary:visible');
await p.waitForTimeout(4000);
console.log((await ctx.cookies()).map(c => c.name));            // cookie stored?
await p.reload();                                               // survives refresh?
```

Use `:visible` on selectors — SPA shells contain hidden inputs that match plain
`input` and make waits resolve against the wrong element.

## 6. Read a live site's design tokens (compare to reference)

```js
for (const sh of document.styleSheets) {
  try { for (const r of sh.cssRules) {
    if (r.selectorText && /:root|html\[/.test(r.selectorText) && r.style)
      for (const prop of r.style)
        if (prop.startsWith('--')) console.log(prop + ': ' + r.style.getPropertyValue(prop));
  } } catch (e) {}   // cross-origin sheets throw
}
```

## 7. Drive a two-player flow in one process (matchmaking, lobbies)

Open two pages in one browser rather than two machines; it is the fastest way to
exercise a queue, a room code, or any paired flow. Register a unique account per
page — hard-coded credentials against durable storage pass once and fail
thereafter.

```js
async function mk(name) {
  const p = await (await b.newContext()).newPage();
  await p.goto(BASE, { waitUntil: 'networkidle' });
  await p.fill('input[placeholder="username"]', name + Date.now().toString(36));
  await p.fill('input[placeholder="password"]', 'testpass123');
  await p.click('text=Create account');
  await p.waitForTimeout(2200);
  return p;
}
const A = await mk('probeA'), B = await mk('probeB');
await A.click('text=Quick Match'); await A.waitForTimeout(300);
await B.click('text=Quick Match'); await A.waitForTimeout(2500);
await A.screenshot({ path: '/tmp/board.png' });
```

Two independent contexts give each page its own `localStorage`, so a saved
token in one does not silently sign the other in.

## 8. Serve a local build to a Windows browser from WSL

```bash
cat /mnt/c/Users/<user>/.wslconfig      # look for networkingMode=mirrored
hostname -I                              # LAN fallback address
```

Under `networkingMode=mirrored` WSL shares the Windows network stack, so
`http://localhost:<port>` opens from the Windows browser with no port
forwarding. Otherwise hand over `http://<lan-ip>:<port>`. Bind the server to
`0.0.0.0`, and confirm all three before sharing the link — a 200 on the page
alone does not prove a WebSocket path works:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:$PORT/            # 200
curl -s -o /dev/null -w '%{http_code}\n' http://$(hostname -I | awk '{print $1}'):$PORT/  # 200
curl -s -o /dev/null -w '%{http_code}\n' \
  -H 'Connection: Upgrade' -H 'Upgrade: websocket' \
  -H 'Sec-WebSocket-Version: 13' -H 'Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==' \
  http://127.0.0.1:$PORT/                                                  # 101
```

## 9. Is the data even reaching the client?

Fetch the payload the client receives, not the source file — a server-side
field whitelist drops newly added keys silently, so the UI renders a placeholder
for data you can `curl` fine.

```bash
curl -s $BASE/api/items | python3 -c "
import json,sys; d=json.load(sys.stdin)
row=d['items'][0] if 'items' in d else d['cards'][0]
print('keys:', list(row.keys())); print('field:', row.get('image'))"
# then confirm the asset itself is servable
curl -s -o /dev/null -w '%{http_code}\n' "$BASE/$(row_image_path)"
```

## Rootless Chromium libs

```bash
cd /tmp && apt-get download libnspr4 libnss3 libasound2t64
mkdir -p ~/local-libs && cd ~/local-libs
for p in /tmp/libn*.deb /tmp/libasound2*.deb; do dpkg-deb -x "$p" .; done
export LD_LIBRARY_PATH="$HOME/local-libs/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
```
