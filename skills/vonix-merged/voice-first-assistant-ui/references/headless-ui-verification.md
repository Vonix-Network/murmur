# Verifying a canvas/voice UI in a headless browser

You cannot hear the microphone, so verify the paths separately: logic with stubs, pixels with probes, layout with a screenshot plus a vision pass.

## Stub the speech APIs before the page loads

Install the stub with `Page.addScriptToEvaluateOnNewDocument` and then navigate, so it exists before app code captures `window.SpeechRecognition`:

```js
class FakeSR {
  constructor(){ this._t = []; }
  start(){ this.onstart && this.onstart();
    this._t.push(setTimeout(()=> this.onresult && this.onresult({ resultIndex:0, results:[mk('hey jarvis who is on all the servers', true)] }), 350));
    this._t.push(setTimeout(()=> this.onend && this.onend(), 800)); }   // or never fire onend to test the stuck-session path
  abort(){ this._t.forEach(clearTimeout); this.onend && this.onend(); }
  stop(){ this.abort(); }
}
function mk(t, fin){ const a=[{transcript:t}]; Object.defineProperty(a,'isFinal',{value:fin}); return a; }
window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
Object.defineProperty(navigator,'mediaDevices',{ value:{ getUserMedia: async () => ({ getTracks: () => [] }) }, configurable:true });
```

- Script a **sequence of sessions** (increment a counter in `start()`) to test wake → command → follow-up; emit canned transcripts per session instead of relying on timing luck.
- Emit an *interim then final* variant of the same sentence to prove the truncation fix: assert the full command lands in the UI, not a suffix.
- Stub notification/audio failures silently — a throw inside a notification path must not break the voice lane.

## Long-running work inside the page

`js()` awaits returned promises and the CDP call times out in a few seconds. Kick the work off and poll a global instead of awaiting it:

```js
js("(()=>{window.__r='pending';(async()=>{try{window.__r=JSON.stringify({ok:await work()})}catch(e){window.__r='ERR '+e.message}})();return 'started'})()")
// then poll: js("window.__r") until it is not 'pending'
```

## Canvas rendering probes

A canvas can be genuinely blank when `document.visibilityState === 'hidden'`: `requestAnimationFrame` is paused in a background/headless tab, so nothing draws. Check visibility first, then count non-transparent pixels:

```js
const c = document.querySelector('#graph'), d = c.getContext('2d').getImageData(0,0,c.width,c.height).data;
let n = 0; for (let i=0;i<d.length;i+=4) if (d[i+3] > 8) n++;
```

Give the app a hidden-window heartbeat (a slow `setInterval` repaint) and a synchronous first paint after data load; then expose the renderer instance (`window.__graph`, `window.__orb`) with a `paint()` method so the probe can force a frame. A screenshot plus a vision pass is for layout and legibility ("labels overlap in dense clusters"), not for proving the draw happened.

## Real audio through the real STT path

Muted logic stubs prove routing; they do not prove transcription. When you have no microphone, synthesize the sentence instead:

```bash
powershell -NoProfile -File scripts/synth-speech-wav.ps1 -Text "hey jarvis who is on all the servers and how many players are on <server-name>" -Out <app>/ui/_selftest.wav
```

Serve it from the app's static directory and run it through the app's own code inside the page:

```js
const buf = await (await fetch('/_selftest.wav')).arrayBuffer();
const ctx = new (window.AudioContext||window.webkitAudioContext)({sampleRate:16000});
const audio = await ctx.decodeAudioData(buf);
const text = await window.whisperSTT.transcribe(audio.getChannelData(0));   // the app's real entry point
```

- **Assert the whole sentence**, including the wake phrase and a proper noun from the user's own vocabulary — a substring pass is exactly what a truncating wake implementation produces.
- Report **first pass vs steady state separately** (model load/warm-up vs real inference), and give both numbers in seconds of audio to seconds of wall time.
- Copy the WAV out of the static directory when finished so it is not shipped.

## Browser-session hygiene

- Named browser sessions can leave a locked `.port` file behind; the next call fails in the harness rather than in your code. Use a fresh session name (or clear the stale runtime file) and continue.
- Confirm what the page is actually being served: static handlers that read from disk per request pick up edits without a restart, but a cached/app-mode window needs an explicit reload — send `F5` via `AppActivate` + `SendKeys`, or relaunch the app window, then re-probe the DOM.
- **Batch navigate + probe in one call.** The page can reload between separate browser calls, so a probe written in an earlier call runs against a fresh document and reports zero bubbles, no module, and a reset state — which reads as a broken build. Navigate, wait, act and read back inside a single call; treat "everything is empty" between calls as a lost page, not a regression.

## Prove a UI defect exists before fixing it

An owner report ("I can still click to change state") may be true of a route you already fixed. Enumerate every route that serves the component and probe each one — the old page can keep the demo binding while the new page is clean, and the user is on the old one. A fix verified on one surface is not a fix.

Grep the **served** bytes for a marker unique to the change before concluding it landed:

```bash
curl -s http://127.0.0.1:PORT/ui/app.js | grep -c 'UNIQUE_MARKER'
```

A 200 with the old body means the process is serving a previous build. Confirm the on-disk file has the marker too; if both do, the defect is in the page's script ordering (an earlier script re-enabling the behaviour) rather than in the patch.

## Do not trust a vision pass for measurement

A vision model reading a screenshot will confidently report overlaps and misread short strings (a badge that is `display:none` at a 0×0 rect, `418 passed` read as `41%`). Use it for legibility and layout *impressions* only. Settle every geometry claim with the DOM:

```js
(() => {
  const host = document.getElementById('chat').getBoundingClientRect();
  let worst = 0, who = '';
  document.querySelectorAll('#msgs .b').forEach(b => {
    const r = b.getBoundingClientRect();
    const over = Math.max(0, r.right - host.right, host.left - r.left);
    if (over > worst) { worst = over; who = b.className; }
  });
  return 'worstOverflow=' + Math.round(worst) + 'px ' + who;
})()
```

Also check `el.offsetParent !== null` plus the computed `display` before believing a chip/overlay is visible, and confirm the screenshot file's mtime is fresh if a capture path is reused across calls.
