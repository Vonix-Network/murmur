# Extracting request bodies from upstream source

A port that reproduces the wire *shape* but drops body fields looks perfect in every
structural test and silently ignores its callers. This is the recipe for recovering
body fields mechanically, and for finding the ones a first-pass extractor missed.

## The three shapes upstream uses

Handlers build request bodies in at least three ways, and an extractor written against
the first will miss the other two without erroring.

```ts
// A) inline literal — easy, and the only shape most extractors handle
await rest.post(Routes.x(args.id), { body: { name: args.name } });

// B) direct assignment with a presence guard
const body = {};
if (args.nick !== undefined) body.nick = args.nick;

// C) declarative list the handler loops over — the one that gets missed
const body = { name: args.name };
const passthrough = ['type', 'topic', 'position'] as const;
for (const key of passthrough) {
  const v = (args as Record<string, unknown>)[key];
  if (v !== undefined) body[key] = v;
}
// or an inline array in the loop head:
for (const key of ['content', 'embeds', 'tts'] as const) { … }
```

Shape C is common precisely because it is tidy, and it is the one whose field list lives
in a separate statement from the body it fills — so a parser anchored on `body.key =`
sees one field and reports success.

## Recover the list, per tool

Walk the upstream source once, mapping each `defineTool({ name: '…' })` to its file, then
pull the field list out of that file's handler.

```python
import os, re, json

ROOT = '<upstream>/src/tools'

def tool_name(src):
    m = re.search(r"name:\s*'([a-z0-9_]+)'", src)
    return m.group(1) if m else None

def body_fields(src):
    """Every argument key the handler copies into the request body."""
    keys = []
    # fixed keys set outside the loop:  const body = { name: args.name };
    m = re.search(r'const body(?:\s*:\s*Record<string,\s*unknown>)?\s*=\s*\{(.*?)\};', src, re.S)
    if m:
        keys += re.findall(r'([a-z0-9_]+)\s*:', m.group(1))
    # shape C: a named list
    m = re.search(r'const passthrough\s*=\s*\[(.*?)\]\s*as const', src, re.S)
    if m:
        keys += re.findall(r"'([a-z0-9_]+)'", m.group(1))
    # shape C: an inline list in a loop head
    m = re.search(r'for \(const key of \[(.*?)\]', src, re.S)
    if m:
        keys += re.findall(r"'([a-z0-9_]+)'", m.group(1))
    # shape B: guarded assignment
    keys += re.findall(
        r'if\s*\(\s*args\.([a-z0-9_]+)\s*!==\s*undefined\s*\)\s*body\.\1\s*=', src)
    seen, out = set(), []
    for k in keys:
        if k not in seen:
            seen.add(k); out.append(k)
    return out
```

Then **remove routing keys**: anything in the tool's own `path_args`, plus header values
such as `audit_reason`. Sending either in a body is a `400` and, worse, means the spec
confused a path segment with a body field.

## Find what the first pass missed, without reading 200 files

Diff the extracted body against the tool's published schema. This is the cheap detector:

```python
ROUTING = {'guild_id', 'channel_id', 'message_id', 'user_id', 'role_id', …}

suspect = []
for name, meta in catalog_meta.items():
    if meta['exec']['kind'] != 'rest':
        continue
    body = [b['key'] for b in meta['exec']['body']]
    props = schemas[name]['properties']
    path_args = set(meta['exec'].get('path_args') or [])
    unsent = [p for p in props
              if p not in body and p not in path_args
              and p not in ROUTING and not p.startswith('__')]
    if len(unsent) >= 3:            # tolerate one or two real exceptions
        suspect.append((len(unsent), name, unsent))
```

On a real 222-tool port this produced 29 candidates, of which 16 were genuine defects
and the rest were legitimate (routing arguments the schema also accepts, fields the
handler genuinely discards). **Read the candidates; do not auto-apply them** — that
shortlist is small enough for judgement and large enough to contain every real miss.

## Prove the fix on the wire, not in the catalog

An emitted-body gate, asserting per tool:

```rust
#[test]
fn every_passthrough_field_reaches_the_body_spec() {
    for (tool, expected) in PASSTHROUGH {
        let have = body_keys(tool);          // from the catalog meta
        let missing: Vec<_> = expected.iter().filter(|k| !have.contains(*k)).collect();
        assert!(missing.is_empty(), "{tool} drops {missing:?} from its request body");
    }
}

#[test]
fn routing_arguments_are_not_body_fields() {
    // path_args and audit_reason must never appear in `body`
}
```

And run the **negative control**: revert one tool to its thin spec in a throwaway copy of
the tree and confirm the gate fails naming the exact fields. A body-forwarding gate that
ever fails on the broken tree has proved nothing.

## Why this class hides so well

- The schema is correct, so schema tests pass.
- The request is well-formed, so the remote service returns `200`.
- The tool reports success, so the caller believes the argument took effect.
- Nothing in the diff looks wrong: one field is a valid body.

The only observable is behaviour the caller has to check by hand — "I asked for a category
and got a text channel". Treat any owner report of *"I set X and it behaved as if I had
not"* as a body-forwarding defect until the emitted body is read.
