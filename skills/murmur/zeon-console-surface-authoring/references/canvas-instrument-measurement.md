# Proving a canvas instrument actually encodes data

A gauge, orb or chart is an instrument only if its geometry changes when the number changes.
A suite that asserts the canvas is painted passes against a picture that encodes nothing, and
so does a screenshot that looks good. This is how to prove the response, and the three probe
shapes that look reasonable and measure the wrong thing.

## The working proof: pixel diff with the ambient animation frozen

Compare two full-resolution captures of the canvas as data URLs and count differing bytes:

```js
var png = function () {
  var cv = document.querySelector('#orb-stage canvas');
  return cv ? cv.toDataURL('image/png') : null;
};
function diff(a, b) {
  if (!a || !b) return null;
  if (a === b) return 0;
  var da = atob(a.split(',')[1]), db = atob(b.split(',')[1]);
  if (da.length !== db.length) return Math.abs(da.length - db.length);
  var n = 0;
  for (var i = 0; i < da.length; i++) if (da[i] !== db[i]) n++;
  return n;
}
```

**Freeze the ambient animation first, or the diff is meaningless.** A pulsing core, a drifting
camera or a rotating hairline changes bytes on their own, so `diff != 0` proves only that
time passed. Pin the amplitude the core reads and leave the rings untouched:

```js
window.AgentOrb.setVolume(0);   // amplitude pinned; rings do not read volume at all
await sleep(1200);              // past one frame of any transition
```

Then drive only the value under test and require a non-zero diff, and require zero diff when
the value is set to the same thing twice:

```
tools 2 vs 32          -> 73251 differing bytes
idle vs running turn   -> 58244 differing bytes
context unknown vs 50% -> 71384 differing bytes, and unknown != zero
```

That last assertion matters most: it proves the "unknown" state is *drawn differently* from a
real value, which is the whole claim that an unknown is not silently rendered as zero.

## Three probes that look right and measure the wrong thing

All three were written against a working instrument and reported "no response". Each is a
plausible idea. Name them so the next attempt skips to the diff.

| probe | why it fails | measured symptom |
|---|---|---|
| Draw the canvas into a fixed square (`260x260`) and sample a radial band | The canvas is not square. Downscaling blurs the 2-4px rings into the core glow, which then dominates | three different values all reported `9724` lit |
| Walk *along* the ring at each angle, low luminance threshold | Each gauge has a full-circle **track** behind it. The track lights every angle | every value reported `180/180` |
| Walk *radially* at one angle across a small window | At radii past the gauge you hit the static bezel ticks, which are lit at every angle by design | every value reported `120/120` |

The shared mistake: **each probe needed to know where the stroke was, and guessed.** The diff
needs to know nothing about geometry, which is exactly why it works on a canvas whose internals
it cannot see.

## If you must measure geometry, read the layout constants from the page

Sampling by assumed radius is guessing. Take `cx`, `cy`, `R` and the device-pixel ratio from
the same expressions the renderer uses (`R = min(W,H) * 0.26`, `cy = H * 0.48` in this HUD) and
convert to device pixels before indexing the buffer:

```js
var dpr = cv.width / cv.getBoundingClientRect().width;   // never assume 1
```

A scanline outward from the centre is the cheapest sanity check that strokes exist at all and
*where* — print radius, colour and luminance every 10px and look for the peaks. Use it to
validate a geometric probe, not to replace the diff.

## Prove a state is ABSENT, not merely different

For a gauge that must draw nothing when its value is unknown, a diff against a known value
proves it differs. It does not prove no arc is drawn. Establish the pair:

- `contextWindow: 0` (unknown) vs `contextWindow: 200000, contextTokens: 0` (known, empty) —
  the diff between these two is what proves "absent" was actually implemented rather than an
  unfilled arc.
- When the two are intentionally identical (no arc either way), say so and prefer asserting the
  code path: the ring function returns before stroking when `p == null`.

## Report the failed probes

When a measurement says the feature is broken and the feature is fine, that is a finding about
the probe. Say which probe was wrong and why, then fix the probe — do not "fix" working code to
satisfy a bad instrument. Three consecutive false negatives on a working orb would otherwise
read as three failed fixes.
