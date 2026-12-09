# Knowledge-graph UI

`server/graph.js` indexes `config.graph.roots` (`C:/Users/Pargon/DEV`, cap 4,500 nodes,
`truncated:true` — the index is not complete, so `find_workspace`/`ask_graph` only see what fits).
Extension hubs (`.js`, `.md`, ...) add clustering the folder tree cannot express.

## Three projections (`ui/graphview.js`)
| Mode | Interaction |
|---|---|
| `3d` | drag to rotate (with inertia), wheel to dolly, idle drift rate-limited to ~30 fps |
| `2d` (Map) | drag nodes to pin, wheel zooms toward the cursor, drag empty space to pan |
| `rings` | deterministic radial layout by depth — **physics is disabled here**, otherwise gravity collapses the rings into a blob |

Shared: click selects (detail panel: Focus / Copy path / Clear), double-click focuses, right-click
clears, `F` fits, `Esc` clears, search focuses a path.

## Readability rules that matter
- **LOD:** files draw at 0.42 alpha below `zoom < 1.15`; folders and hubs stay bright.
- **Labels:** only selection, hover, hubs and dirs at depth ≤ 2 are candidates, then collisions are
  rejected by bbox. Below zoom 2 no file labels are emitted.
- **Depth cue:** 3D alpha is `0.3 + 0.7*perspective`, so far nodes recede instead of looking flat.
- **Hub halos** are drawn in a pass *before* the nodes, so a nearer node can never cover them.
- **Hit test:** 3D weights distance by `1/perspective`, so the near node wins when two overlap.
- **Fit:** both axes independently (`W/2ex`, `H/2ey`); 3D compensates the 1.5× projection factor.
- **Default depth filter is 4.** "all depths" is one dropdown away; 4,500 nodes in one view is
  inherently a hairball.

## Performance
- First paint is synchronous (`build()` settles ~70 iterations then draws). Never depend on
  `requestAnimationFrame`: it is throttled to zero in a hidden/background window.
- A 400 ms heartbeat repaints while `dirty` if rAF is stalled.
- `setMode` and `resize` are exported so the controller can re-measure a canvas that was hidden
  (a hidden canvas measures 1×1 and would otherwise stay blank).
- Measure with `window.__graph.debug()` (scale, zoom, settleFrames, projections).
