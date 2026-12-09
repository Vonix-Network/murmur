# Data-derived layout: making a visualization mean something

A visualization whose geometry comes from array index looks like the thing and encodes
nothing. Two files in one folder land on opposite arms; depth is unreadable; the picture is
decoration. This is the recipe for deriving geometry from the data instead, and the gate that
stops it silently reverting.

## The tell

Read the layout function and find what feeds the position:

```js
var arm = i % ARMS;                    // index — decorative
var radius = 0.10 + Math.pow(t, 0.55) * 1.02;   // t = i / (n-1) — also index
```

If every input is `i`, `n`, or a hash of the id, the shape is a hash function wearing a
costume. An operator cannot navigate it and the owner will eventually say it means nothing.

## Derive from the structure that actually exists

Extract the real hierarchy first, with a probe against the LIVE payload rather than the
schema you assumed:

```js
var d = await (await fetch('/api/graph', {headers: authHeaders})).json();
// inspect the SHAPE, not a sample
({ nodes: d.nodes.length, first: d.nodes[0], depths: /* histogram */ })
```

Measured on a workspace graph: ids were **integers** (`0`, `1`, `2`), depth was correct, and
all hierarchy lived in `parent`. A first attempt split the id on `/` — which gave every node
its own top-level name and therefore its own arm, decorative in a new way. **The structure is
wherever the payload actually puts it, and the id is usually not a path.**

Map one visual dimension to one real property, with no dimension wasted:

| visual | data |
|---|---|
| radius | depth — root in the core, spiral winds out as the tree deepens |
| arm | **sector**: the highest ancestor BELOW the root |
| angle within arm | sibling order under the parent |
| node size | kind (a directory is a landmark) |
| pull toward core | degree (a hub is important wherever it sits) |

## The sector, not the root

Returning the root ancestor gives every node the same answer and therefore ONE arm for the
whole tree — a spiral with no sectors, which looks fine and encodes nothing. Walk up until the
NEXT hop would be the root; the node you stopped at is the sector head. Bound the walk so a
parent cycle degrades instead of hanging:

```js
function sectorOf(node) {
  var cur = String(node.id), sector = cur, seen = {};
  for (var guard = 0; guard < 64; guard++) {
    if (cur in seen) return sector;                 // cycle: stop where we re-entered
    seen[cur] = 1;
    var parent = parentOf[cur];
    if (parent == null || parent === cur) return sector;
    if (depthOf[parent] === 0) return cur;          // parent is the root => cur is a sector
    cur = parent; sector = cur;
  }
  return sector;
}
```

Assign arms in first-seen order (`armIndex[top] = armCount++ % ARMS`) so a subtree is
contiguous along one arm and the same folder keeps the same arm across reloads.

## Gate the GEOMETRY, not "does it draw"

A suite that asserts the canvas is painted passes against every version of this bug. Assert
the relations instead, against a tree shaped like the live payload — integer ids, hierarchy
only in `parent` — because that is the shape that broke both attempts:

1. each top-level directory owns a **distinct** arm;
2. **every file shares its sector's arm** (this is the one that fails on index-based layout);
3. depth 0 is nearer the core than depth 1, which is nearer than depth 2;
4. every node at one depth sits on one ring (spread within tolerance);
5. a parent cycle degrades, does not hang;
6. an empty payload does not throw.

**Evaluate the real function source rather than exporting a test seam.** A test-only
`window.__layout` is the seam that lets a gate pass while the product path differs — the exact
failure class this skill keeps hitting elsewhere. Slice the function text out of the HTML by
brace-counting and `new Function` it with its closed-over constants:

```js
const start = src.indexOf('function buildLayout(nodes) {');
let depth = 0, end = -1;
for (let i = start; i < src.length; i++) {
  if (src[i] === '{') depth++;
  else if (src[i] === '}') { depth--; if (depth === 0) { end = i + 1; break; } }
}
const buildLayout = new Function('ARMS','TAU','hash01','colourFor',
  src.slice(start,end) + '\nreturn buildLayout;')(ARMS, TAU, hash01, colourFor);
```

**Write the test's own tree-walk independently of the implementation.** If the gate reuses the
implementation's helper it is a tautology. Measured: the test's walk had the same
walk-to-the-root bug as the first implementation, so it reported `arms={}` and looked like an
implementation failure; fixing it to stop *before* the root made both agree for the right
reason.

## Mutation-prove it, and make the failure name the defect

Restore `i % ARMS` and require the contiguity assertion to fail with the node and the sector
named:

```
FAIL  every file shares its top-level directory's arm
      [node 21 arm 1 but its sector plugins owns 3]
```

That sentence is still actionable in six months; `expected true, got false` is not.

## Animate the build, once

If the shader already has a spawn progress uniform, replay it the first time real data lands
so the disc assembles outward from the core as the tree is read — shallow nodes seeded early
arrive first. Two guards matter: only on the **first** fill, and only when the node count
grew, or every refresh re-animates a two-second entrance behind the operator's eyes. Honour
`prefers-reduced-motion` by starting at progress 1.
