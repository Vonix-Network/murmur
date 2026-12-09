# Browser screenshot + layout-gate harness for a web playable artifact

Purpose: make "I looked at it" a repeatable, checkable step instead of a claim.
Copy into `scripts/ui-shot.js`, adjust the selectors, and **verify it runs** before
handing it to a worker.

Prerequisites: a running server, and a browser binary plus driver.

```bash
npm install --save-dev playwright-core   # driver only, no bundled browser
# Point at an existing Chromium rather than downloading one:
CHROME_PATH=$HOME/.hermes/tools/chromium-1208/chrome-linux64/chrome
# WSL/rootless Chromium usually needs the shared libs on LD_LIBRARY_PATH:
export LD_LIBRARY_PATH=$HOME/.hermes/cache/scratch/vonix-chromium-libs/root/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH
```

```js
#!/usr/bin/env node
'use strict';
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright-core');

const args = process.argv.slice(2);
const argOf = (n, d) => { const i = args.indexOf(n);
  return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const PORT = argOf('--port', '8899');
const OUT  = path.resolve(argOf('--out', 'docs/shots'));
const CHROME = process.env.CHROME_PATH ||
  path.join(process.env.HOME, '.hermes/tools/chromium-1208/chrome-linux64/chrome');
fs.mkdirSync(OUT, { recursive: true });

const sleep = ms => new Promise(r => setTimeout(r, ms));

(async () => {
  const browser = await chromium.launch({
    executablePath: CHROME, args: ['--no-sandbox', '--disable-gpu'] });

  // Collect page errors — a silently-thrown handler is a defect, not noise.
  const mk = async () => {
    const p = await browser.newPage({ viewport: { width: 1500, height: 1050 } });
    p.errors = [];
    p.on('pageerror', e => p.errors.push('PAGEERROR: ' + e.message));
    p.on('console', m => { if (m.type() === 'error') p.errors.push('CONSOLE: ' + m.text()); });
    await p.goto(`http://127.0.0.1:${PORT}/`, { waitUntil: 'networkidle' });
    await p.waitForTimeout(900);
    return p;
  };
  const shot = (p, name) => p.screenshot({ path: path.join(OUT, name + '.png') });

  // Two throwaway accounts. Generate UNIQUE names: if the app persists users,
  // a hard-coded fixture name is taken on the second run and the suite can
  // never pass twice.
  const stamp = Date.now().toString(36);
  const A = await mk();
  await A.fill('input[placeholder="username"]', 'ui' + stamp + 'a');
  await A.fill('input[placeholder="password"]', 'testpass123');
  await A.click('text=Create account');
  await A.waitForTimeout(2200);
  await shot(A, '01-lobby');

  const B = await mk();
  await B.fill('input[placeholder="username"]', 'ui' + stamp + 'b');
  await B.fill('input[placeholder="password"]', 'testpass123');
  await B.click('text=Create account');
  await B.waitForTimeout(2200);

  // Pair them through the real matchmaking path.
  await A.click('text=Quick Match'); await A.waitForTimeout(400);
  await B.click('text=Quick Match'); await A.waitForTimeout(2800);
  await shot(A, '02-board');
  await shot(B, '03-board-opponent-view');

  // Interact once so the post-action state is captured too.
  for (const b of await A.locator('.actbar button, .mvs button').all()) {
    if (await b.isEnabled()) { await b.click({ timeout: 2000 }); break; }
  }
  await A.waitForTimeout(1500);
  await shot(A, '04-after-action');

  // --- layout gate: the whole board must fit one viewport, no scrolling ---
  console.log('\n=== zero-scroll check ===');
  let bad = 0;
  for (const [w, h] of [[1500,1050],[1366,768],[1280,800],[1280,900]]) {
    await A.setViewportSize({ width: w, height: h });
    await A.waitForTimeout(600);
    const m = await A.evaluate(() => {
      const hand = document.querySelector('.hand');
      return {
        doc: document.documentElement.scrollHeight - window.innerHeight,
        hand: hand ? Math.max(0, hand.scrollWidth - hand.clientWidth) : 0,
      };
    });
    const fails = m.doc > 2 || m.hand > 2;
    if (fails) bad++;
    console.log(`  ${w}x${h}: doc overflow ${m.doc}px, hand overflow ${m.hand}px` +
      (fails ? '  <-- FAILS' : '  OK'));
  }
  console.log(bad ? `  FAIL: ${bad} viewport(s) scroll`
                  : '  PASS: no scrolling required');

  console.log('\n=== console errors ===');
  console.log(A.errors.length ? A.errors.join('\n') : 'none');
  await browser.close();
})().catch(e => { console.error('UI SHOT FAILED:', e.message); process.exit(1); });
```

## Rules this harness exists to enforce

- **Run it against the unfixed build first.** A gate that has never failed has
  not been shown to detect anything. The measured overflow number is also the
  most useful thing you can put in a worker's brief.
- **Look at the screenshots.** Producing files is not reviewing them. The board
  shot is the one that matters; a run without it is incomplete.
- **Selector pitfalls:** Playwright rejects comma-joined `text=` selectors
  (`button:has-text("X"), text=X` throws a parse error). Use
  `getByRole('button', { name: 'X', exact: false })`.
- **`playwright-core` needs `executablePath`.** Unlike full `playwright` it
  downloads no browser, which is what you want on a box that already has
  Chromium — but every `launch()` must point at one explicitly.
- **Commit the shots** (`docs/shots/`) so the visual evidence outlives the run
  and a later session can diff the board against the previous generation.
