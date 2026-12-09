# Parity tooling recipes

Concrete techniques for capturing an upstream baseline, extracting specs from upstream
source, and diffing a port against the capture. Language-neutral in shape; examples in
Node/Python because that is usually the language the upstream is written in.

## Capture the baseline from the running upstream

Drive the real process over its own transport and save the raw lines. Two variants, selected
by configuration, in one script:

```js
function capture(extraEnv, label) {
  return new Promise((resolve, reject) => {
    const child = spawn(CLI, ['serve'], {
      stdio: ['pipe', 'pipe', 'pipe'],
      // Synthetic credential: config parses, every remote call fails at auth.
      // Safety middleware runs BEFORE the remote layer, so gates are observable
      // without a real credential.
      env: { ...process.env, UPSTREAM_TOKEN: 'X'.repeat(70), ...extraEnv },
    });
    const raw = {};
    // ...newline-framed JSON-RPC loop, recording raw[<id>] = the literal line...
    // resolve({ initialize, items, raw })  <-- keep `raw`
  });
}
const withFeature = await capture({ OPTIONAL_FEATURE: 'enabled' }, 'with');
const without     = await capture({}, 'without');
```

A complete harness is worth keeping as `scripts/capture-baseline.mjs`: it is the artifact the
parity tests cite, and a reviewer will want to re-run it.

Record in the saved file: upstream repo, package, version, commit, integrity hash, runtime
version, and the env each variant was captured under.

## Diff the variants to learn what moves

Do not assume the variants differ only in counts.

```js
const byName = (items) => Object.fromEntries(items.map((t) => [t.name, t]));
const A = byName(withFeature.items), B = byName(without.items);
const differing = [];
for (const n of Object.keys(A)) {
  if (JSON.stringify(A[n]) !== JSON.stringify(B[n])) differing.push(n);
}
// Then classify the difference, e.g. a field leaving `required`:
const reqDiff = differing.filter((n) =>
  JSON.stringify(A[n].inputSchema?.required) !== JSON.stringify(B[n].inputSchema?.required));
```

Print the classification, not just the count: "96 differ, and each is exactly `field` moving
out of `required`" is what becomes a test assertion.

## Extract route/endpoint templates mechanically

Call the upstream's OWN template helpers with sentinels in place of arguments, using a proxy
that records every property read:

```js
const PH = (f) => `__PH_${f}__`;
const argProxy = () => new Proxy(function () {}, {
  get(_t, prop) {
    if (prop === 'then' || typeof prop === 'symbol') return undefined; // never look like a promise
    return PH(String(prop));
  },
});

// Route expression taken from upstream source: Routes.channelMessages(args.channel_id)
const path = new Function('__R', '__A',
  `return (function (Routes, args) { return Routes.${routeName}(${innerRaw}); })(__R, __A);`
)(Routes, argProxy());

const pathArgs = [];
const template = path.replace(/__PH_([A-Za-z0-9_]+)__/g, (_a, f) => {
  pathArgs.push(f);
  return `{${f}}`;
});
```

Resolving the helper from the upstream's own dependency (for example a `routes` module the
upstream itself calls) means the template comes from the library upstream executes, not from
your reading of it.

Extraction needs a small honest parser to find the call sites: balanced-bracket scanning that
respects strings and nesting, and a top-level-comma finder for splitting arguments. Regular
expressions alone mis-split on nested literals.

## Record optional-with-default fields as data

Upstream often writes `key: args.x ?? false`. Dropping the `?? false` changes the request
body. Emit it as a three-way presence rule:

```js
// always  -> send the argument's value
// present -> omit the key when the caller omitted it
// default -> send the argument, else this literal
{ key: 'tts', from: 'tts', when: 'default', default: false }
```

The port's executor then has exactly three branches, and the default is a value copied from
upstream rather than re-typed from memory.

## Compare served bytes to the captured raw line

```js
const line = baseline.raw.items;                        // the literal upstream line
const start = line.indexOf('"result":') + '"result":'.length;
const end   = line.lastIndexOf('"jsonrpc":');
const payload = line.slice(start, end);                 // result payload only
assert(served === payload);                             // raw text, not parsed
```

If the port embeds a pre-serialized asset, re-serialize the captured entries in upstream's
key order at build time, and assert build-time equality too, so a rebuild that reorders keys
fails immediately rather than at review.

Why raw text: many JSON libraries deserialize objects into key-sorted maps. Parsing both
sides and re-serializing makes key order invisible, and can produce a false mismatch against
an ordered asset, which reads as a parity failure that is not one.

## Benchmark upstream vs port on the same sequence

Drive both over the same transport with the same requests; report the median of N runs and
peak RSS from the high-water mark:

```js
const st = readFileSync(`/proc/${child.pid}/status`, 'utf8');
const rssKb = Number(st.match(/VmHWM:\s+(\d+)\s+kB/)[1]);   // high-water, not a sample
```

Include a parity assertion in the benchmark itself (`items_match`, `response_bytes_match`,
`gate_match`): a speed win that changes the payload is not a speed win.

## Local mock of the remote API

For a port of a remote-API client, a mock plus a base-URL override makes the whole path
exercisable with no real credential:

- Strict by default: wrong auth returns 401 with the real error body; an unknown route returns
  404, so a wrong path fails loudly instead of being absorbed.
- Implement only the routes the exercised operations need; add them as the tests demand. Note
  that a missing route surfaces as a 404, which is a test gap, not a product defect.
- Expose the recorded requests on a side channel so a test can assert the outbound body, the
  audit header, and that no credential leaked into a payload.

## Side-channel request log

Serve the request log on a second port rather than adding a debug route to the mock's own
namespace, so a probe cannot collide with a real endpoint:

```js
http.createServer((req, res) => {
  if (req.url === '/__requests') { res.end(JSON.stringify(requests)); return; }
  res.writeHead(404).end();
}).listen(PORT + 1, '127.0.0.1');
```
