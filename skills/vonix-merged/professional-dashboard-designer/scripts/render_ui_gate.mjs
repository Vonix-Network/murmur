#!/usr/bin/env node
/**
 * Gate a UI candidate by rendering it, not by reading its diff.
 *
 * Drives headless Chrome over CDP: loads the page with a session cookie, walks
 * each tab, screenshots at two widths, and reports what actually rendered plus
 * every console error (CSP violations arrive here as Log.entryAdded errors).
 *
 * Setup:
 *   google-chrome --headless=new --disable-gpu --no-sandbox \
 *     --remote-debugging-port=9222 --user-data-dir=/tmp/cdpprof \
 *     --password-store=basic --no-first-run about:blank   # run in BACKGROUND
 *
 * Usage:
 *   node render_ui_gate.mjs <baseUrl> <sessionToken> <outDir> [cookieName] [cookieDomain]
 *
 * The cookie must be set for the PARENT domain (e.g. .example.com) or the page
 * will render signed-out and you will conclude the candidate broke login.
 *
 * Interpreting the report:
 *   - inlineScripts > 0  => CSP `script-src 'self'` will block it; fail the gate
 *   - inlineStyles  > 0  => CSP `style-src 'self'` blocks style="" attributes
 *     (CSSOM writes are NOT gated, so this is about authored attributes only)
 *   - a chart path with <2 points means the series is empty, not that it styled badly
 *   - horizontalOverflow true at a width means a layout break the owner sees first
 *
 * This proves survival and wiring. It does NOT judge aesthetics — read the PNGs
 * with a vision pass for that, and re-shoot after every CSS fix, because opacity
 * and contrast defects look "correct but sparse" rather than broken.
 */
import { writeFileSync, mkdirSync } from "node:fs";

const [base, token, outDir, cookieName = "session", cookieDomain] = process.argv.slice(2);
if (!base || !token || !outDir) {
  console.error("usage: render_ui_gate.mjs <baseUrl> <token> <outDir> [cookieName] [cookieDomain]");
  process.exit(2);
}
const cdp = process.env.CDP_URL || "http://127.0.0.1:9222";
mkdirSync(outDir, { recursive: true });

// Tabs are discovered from the DOM so this works on a page whose tabs differ.
const widths = (process.env.GATE_WIDTHS || "1400,1920").split(",").map(Number);

const targets = await (await fetch(cdp + "/json/list")).json();
const target = targets.find((p) => p.type === "page");
if (!target) {
  console.error("no CDP page target; is headless Chrome running on " + cdp + "?");
  process.exit(3);
}
const ws = new WebSocket(target.webSocketDebuggerUrl);
let id = 0;
const waiting = new Map();
const consoleErrors = [];
const failedRequests = [];

await new Promise((r) => {
  ws.onopen = r;
});
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) waiting.get(m.id)(m);
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error") {
    consoleErrors.push(m.params.entry.text);
  }
  if (m.method === "Runtime.exceptionThrown") {
    consoleErrors.push("throw: " + (m.params.exceptionDetails.text || ""));
  }
  if (m.method === "Network.loadingFailed") {
    failedRequests.push(m.params.errorText || "failed");
  }
};
function send(method, params = {}) {
  id += 1;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((r) => waiting.set(id, r)).then((m) => m.result);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function ev(expr) {
  const r = await send("Runtime.evaluate", {
    expression: expr,
    returnByValue: true,
    awaitPromise: true,
  });
  if (r.exceptionDetails) return "ERR " + r.exceptionDetails.text;
  return r.result?.value;
}

await send("Runtime.enable");
await send("Log.enable");
await send("Page.enable");
await send("Network.enable");
await send("Network.clearBrowserCookies");
await sleep(200);

const host = new URL(base).hostname;
await send("Network.setCookie", {
  name: cookieName,
  value: token,
  domain: cookieDomain || host,
  path: "/",
  secure: base.startsWith("https"),
  httpOnly: true,
  sameSite: "Lax",
  expires: Math.floor(Date.now() / 1000) + 900,
});

const report = { tabs: {}, consoleErrors: [], failedRequests: [] };

for (const width of widths) {
  await send("Emulation.setDeviceMetricsOverride", {
    width,
    height: 1200,
    deviceScaleFactor: 1,
    mobile: false,
  });
  await send("Page.navigate", { url: base });
  await sleep(4500);

  // Discover tab buttons rather than hardcoding ids.
  const tabs = await ev(`(() => {
    const els = Array.from(document.querySelectorAll('[data-tab], .nav-tab, nav button'));
    return els.map(e => ({ key: e.dataset.tab || e.textContent.trim().slice(0,24), sel: e.dataset.tab ? '[data-tab="'+e.dataset.tab+'"]' : '' }))
               .filter(t => t.sel);
  })()`);
  const list = Array.isArray(tabs) && tabs.length ? tabs : [{ key: "home", sel: "" }];

  for (const t of list) {
    if (t.sel) {
      await ev(`(() => { const el = document.querySelector('${t.sel}'); if (el) el.click(); return 1; })()`);
      await sleep(3000);
    }
    const stats = await ev(`(() => ({
      visible: document.body.innerText.length > 0,
      textLength: document.body.innerText.length,
      svgs: document.querySelectorAll('svg').length,
      paths: document.querySelectorAll('path[d]').length,
      rows: document.querySelectorAll('tr, .bar-row, li').length,
      inlineScripts: Array.from(document.querySelectorAll('script')).filter(s => !s.src).length,
      inlineStyles: document.querySelectorAll('[style]').length,
      horizontalOverflow: document.documentElement.scrollWidth > window.innerWidth + 1,
      docHeight: document.documentElement.scrollHeight,
    }))()`);

    const key = `${t.key}@${width}`;
    report.tabs[key] = stats;

    const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
    writeFileSync(`${outDir}/${key}.png`, Buffer.from(shot.data, "base64"));
  }
}

report.consoleErrors = [...new Set(consoleErrors)];
report.failedRequests = [...new Set(failedRequests)];
writeFileSync(`${outDir}/report.json`, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));

const hardFails = [];
for (const [k, s] of Object.entries(report.tabs)) {
  if (!s || typeof s !== "object") continue;
  if (s.inlineScripts > 0) hardFails.push(`${k}: ${s.inlineScripts} inline <script> (CSP)`);
  if (s.horizontalOverflow) hardFails.push(`${k}: horizontal overflow`);
}
const cspErrors = report.consoleErrors.filter((e) => /Content Security Policy/i.test(e));
if (hardFails.length || (cspErrors.length && process.env.STRICT_CSP === "1")) {
  console.error("GATE FAIL:\n  " + [...hardFails, ...cspErrors].join("\n  "));
  process.exit(1);
}
process.exit(0);
