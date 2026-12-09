# Driving a product's own API to build demo state

A populated demo is worth far more than an empty shell, and it must be populated through
the product's real write path — never by hand-writing records into its storage or by
faking them in the UI layer. Done properly, the demo *is* evidence the flows work.

This file is the recipe for reverse-engineering a write endpoint from the source: the
request schema, the decision vocabulary, and the read-back that proves the object exists.

## 1. Read the request struct, not the docs

A body that "looks right" returns `body_malformed` / `missing_field` and stops you. Find the
`Deserialize` struct the route actually parses and copy its exact field names and types:

```bash
grep -n '"/api/<route>"' <server-source>            # find the handler arm
grep -n 'read_json::<[A-Za-z:_]*>' <server-source>   # what struct does it parse?
grep -rn 'pub struct <ThatStruct>' <server-source>   # the real fields
```

Notes that cost time:

- `#[serde(deny_unknown_fields)]` means one invented key fails the whole request.
- `#[serde(default)]` fields are genuinely optional; everything else is required even if a
  README example omits it.
- A read-only deployment refuses writes with a distinct code (`writes_disabled`) — that is
  configuration, not a defect. Enable the write flag for the demo instance only.

## 2. A write may queue an approval instead of applying it

Gated products return an *effect id* rather than the written object:

```json
{"request_id":"effect-1","kind":"memory_write","target":"memory:(deployment scope)","preview":"..."}
```

That response is success at the queue stage. The object does not exist yet. Read the pending
queue to confirm admission, then resolve each item.

This is the best possible demo material: the sequence write → queued → approved → visible
demonstrates the product's own permission model end to end, and every resulting object is
provably real.

## 3. Read the decision vocabulary before choosing a word

The resolve endpoint accepts a closed set, often `once | deny`. Sending `approve` is
**denied** — fail-closed, correct, and easy to misread as success because the response is a
well-formed outcome:

```json
{"outcome":"denied","request_id":"effect-1","detail":"unknown choice \"approve\"; expected `once` or `deny`"}
```

Always print and read `outcome` per item. A batch of five "successful" calls that all say
`denied` looks identical to a batch that worked if you only check the HTTP status.

Grep the choice string out of the source: the enum/variant list beside the resolve handler.

## 4. Prove it landed

Re-read the collection after resolving and assert the count and the fields, not just that
the call returned 200:

```bash
curl -s http://127.0.0.1:<port>/api/<collection> | python3 -c \
  'import json,sys; d=json.load(sys.stdin); print(d["total"], [e.get("title") for e in d["entries"]])'
```

Record the whole sequence in a `DEMO-DATA.md` next to the artifact: what was created, through
which endpoint, with which ids, and on which instance. A populated demo that cannot be told
apart from organic usage is a liability the moment someone screenshots it.

## 5. Enabling data-shaped features that need a root

Graph/index features commonly return an error until configured, e.g.
`{"error":"graph indexing is disabled: set ZEON_GRAPH_ROOT to a directory to enable it"}`.
Create a small **realistic** workspace rather than one file: nested directories plus
cross-linking documents, so the graph has genuine structure and depth to render. Verify with
the stats the endpoint reports (`nodes`, `edges`, `dirs`, `files`, `truncated`) and note the
node cap.

## Scope boundary

Populating a demo writes real state. Do it on a disposable instance with its own data
directory, never against a live or owner-facing service, and say which instance the demo
data lives on when handing the preview over.
